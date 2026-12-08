import json
import csv
import io
import re
import subprocess
import sys
import os
import signal
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Area, Customer, Owner, Property, PropertyMedia, FavoriteProperty
from .services import PropertyInputError, save_listing, reset_media_status


# ================= SYSTEM 404 & SUPERUSER GUARD =================

def custom_404(request, exception=None):
    return render(request, '404.html', status=404)


def superuser_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_superuser:
            api_prefixes = (
                '/admn/save/', '/admn/get/', '/admn/media/',
                '/generate-reel/', '/stop-reel/', '/check-reel-status/'
            )
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.path.startswith(api_prefixes):
                return JsonResponse({'status': 'forbidden', 'error': 'Superuser login required.'}, status=403)
            return redirect(f"/admn/login/?next={quote(request.get_full_path(), safe='')}")
        return view_func(request, *args, **kwargs)
    return _wrapped


def admin_login_view(request):
    next_url = request.GET.get('next') or request.POST.get('next') or '/admn/'
    if not next_url.startswith('/admn/'):
        next_url = '/admn/'

    if request.user.is_authenticated and request.user.is_superuser:
        return redirect(next_url)

    error = None
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_superuser:
                login(request, user)
                return redirect(next_url)
            error = "Access denied. Only Superuser accounts can access the Admin Portal."
        else:
            error = "Invalid superuser username or password."

    return render(request, 'admin_login.html', {'error': error, 'next': next_url})


@require_POST
def admin_logout_view(request):
    logout(request)
    return redirect('admin_login')


# ================= HELPERS =================

def clean_phone_number(value):
    digits = ''.join(ch for ch in str(value or '') if ch.isdigit())
    if len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    return digits


def format_whatsapp_number(phone):
    digits = ''.join(ch for ch in str(phone or '') if ch.isdigit())
    if not digits:
        return ''
    if len(digits) == 10:
        return '91' + digits
    return digits


def parse_date_value(value):
    value = (value or '').strip()
    if not value:
        return None
    for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def get_per_page(request):
    per_page = safe_int(request.GET.get('per_page'), 25)
    return per_page if per_page in [10, 25, 50, 100] else 25


def get_all_areas():
    area_names = set(Area.objects.values_list('name', flat=True))
    area_names.update(a for a in Property.objects.exclude(area='').values_list('area', flat=True) if a)
    return sorted(area_names, key=lambda s: s.lower())


def get_user_phone(user):
    if hasattr(user, 'customer_profile') and user.customer_profile.phone:
        return user.customer_profile.phone
    if hasattr(user, 'owner_profile') and user.owner_profile.phone:
        return user.owner_profile.phone
    return ''


def ensure_owner_profile(user):
    # A CRM phone number is not proof of identity. Only explicit user links are trusted.
    owner, _ = Owner.objects.get_or_create(
        user=user,
        defaults={'name': user.first_name or user.username, 'phone': get_user_phone(user)},
    )
    return owner


def map_targeted_tenant(value):
    mapping = {
        'ALL': (True, True, True),
        'FAMILY': (True, False, False),
        'BACHELOR_BOYS': (False, True, False),
        'BACHELOR_GIRLS': (False, False, True),
        'BACHELORS': (False, True, True),
        'FAMILY_GIRLS': (True, False, True),
        'FAMILY_BOYS': (True, True, False),
    }
    return mapping.get(value, (True, True, True))


def tenant_combo_from_property(prop):
    f = prop.suitable_for_family
    b = prop.suitable_for_bachelors_boys
    g = prop.suitable_for_bachelors_girls
    if f and b and g:
        return 'ALL'
    if f and not b and not g:
        return 'FAMILY'
    if not f and b and not g:
        return 'BACHELOR_BOYS'
    if not f and not b and g:
        return 'BACHELOR_GIRLS'
    if not f and b and g:
        return 'BACHELORS'
    if f and not b and g:
        return 'FAMILY_GIRLS'
    if f and b and not g:
        return 'FAMILY_BOYS'
    return 'ALL'


# ================= AREA API =================

@require_POST
def add_area(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized', 'error': 'Login required.'}, status=401)
    name = ''
    if request.content_type and 'application/json' in request.content_type:
        try:
            data = json.loads(request.body)
            name = (data.get('name') or '').strip()
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({'status': 'error', 'error': 'Invalid JSON.'}, status=400)
    else:
        name = (request.POST.get('name') or '').strip()
    if not name or len(name) > 100:
        return JsonResponse({'status': 'error', 'error': 'Enter a valid area name (1-100 characters).'}, status=400)
    existing = Area.objects.filter(name__iexact=name).first()
    if existing:
        return JsonResponse({'status': 'success', 'name': existing.name, 'created': False})
    area = Area.objects.create(name=name)
    return JsonResponse({'status': 'success', 'name': area.name, 'created': True})




@superuser_required
def search_areas(request):
    q = (request.GET.get('q') or '').strip()
    qs = Area.objects.all()
    if q:
        qs = qs.filter(name__icontains=q)
    results = [{'id': a.id, 'name': a.name} for a in qs.order_by('name')[:25]]
    return JsonResponse({'results': results})


# ================= ON-DEMAND REEL PROCESS (SUPERUSER ONLY) =================

@superuser_required
@require_POST
def generate_reel(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)

    if not property_obj.media.exists():
        return JsonResponse({"status": "failed", "message": "Please upload media files before generating a reel."}, status=400)

    if property_obj.media.filter(media_type='VIDEO').exists():
        return JsonResponse({"status": "failed", "message": "Video files are not supported. Upload only images."}, status=400)

    supported = ('.jpg', '.jpeg', '.png', '.webp')
    if not any(m.file.name.lower().endswith(supported) for m in property_obj.media.all()):
        return JsonResponse({'status': 'failed', 'message': 'Reels require at least one JPG, PNG or WebP photo.'}, status=400)

    property_obj.reel_status = 'QUEUED'
    property_obj.reel_video = None
    property_obj.save(update_fields=['reel_status', 'reel_video'])

    script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'utils', 'reel_generator.py')
    proc = subprocess.Popen(
        [sys.executable, script_path, str(property_obj.id)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    property_obj.reel_pid = proc.pid
    property_obj.save(update_fields=['reel_pid'])

    return JsonResponse({"status": "success", "message": "Property added to compiler queue."})


@superuser_required
@require_POST
def stop_reel(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)

    if property_obj.reel_status in ['QUEUED', 'PROCESSING']:
        if property_obj.reel_pid:
            try:
                os.kill(property_obj.reel_pid, signal.SIGTERM)
            except Exception as e:
                print(f"[SYSTEM WARNING] PID {property_obj.reel_pid} stop failed: {e}")

        property_obj.reel_status = 'NOT_GENERATED'
        property_obj.reel_pid = None
        property_obj.save(update_fields=['reel_status', 'reel_pid'])
        return JsonResponse({"status": "success", "message": "Reel compilation stopped."})

    return JsonResponse({"status": "failed", "message": "No active rendering session found."}, status=400)


@superuser_required
def check_reel_status(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)
    reel_url = None
    if property_obj.reel_video:
        try:
            reel_url = property_obj.reel_video.url
        except ValueError:
            pass
    return JsonResponse({"status": property_obj.reel_status, "reel_url": reel_url})


# ================= USER SIDE ROUTINES =================

def public_property_search(request):
    query = (request.GET.get('q') or '').strip()[:150]
    terms = [w for w in re.findall(r'[a-z0-9]+', query.lower()) if len(w) > 2 and w not in {'the', 'for', 'rent', 'want', 'need', 'show', 'property', 'properties', 'please', 'find', 'with', 'near'}]
    qs = Property.objects.filter(review_status='APPROVED', is_active=True).order_by('-id')
    if not terms:
        return JsonResponse({'properties': []})
    from functools import reduce
    import operator
    conditions = [Q(property_name__icontains=w) | Q(area__icontains=w) | Q(location__icontains=w) for w in terms[:8]]
    matches = qs.filter(reduce(operator.or_, conditions))[:4]
    return JsonResponse({'properties': [{'id': p.id, 'title': p.property_name, 'price': str(p.price), 'area': p.area} for p in matches]})


def vh_agent(request):
    return render(request, 'vh_agent.html')


def home(request):
    properties = Property.objects.prefetch_related('media').filter(review_status='APPROVED', is_active=True).order_by('-id')
    user_favorites = []
    if request.user.is_authenticated:
        user_favorites = list(
            FavoriteProperty.objects.filter(user=request.user).values_list('property_id', flat=True)
        )
    return render(request, 'index.html', {
        'properties': properties,
        'user_favorites': json.dumps(user_favorites),
    })


def property_detail(request, pk):
    if not request.user.is_authenticated:
        return redirect(f'/?login_required=1&next={quote(request.get_full_path(), safe="")}')

    if request.user.is_superuser:
        visible = Q()
    else:
        visible = Q(review_status='APPROVED', is_active=True) | Q(posted_by=request.user) | Q(owners__user=request.user)
    property_obj = get_object_or_404(Property.objects.prefetch_related('media').filter(visible).distinct(), pk=pk)
    is_favorite = FavoriteProperty.objects.filter(user=request.user, property=property_obj).exists()
    share_rel = property_obj.get_share_photo_url()
    share_photo_url = f"{request.scheme}://{request.get_host()}{share_rel}" if share_rel else ''
    return render(request, 'property_detail.html', {
        'property': property_obj,
        'is_favorite': is_favorite,
        'share_photo_url': share_photo_url,
        'share_photo_rel': share_rel,
        'amenity_count': property_obj.get_amenity_count(),
    })


def property_preview(request, pk):
    property_obj = get_object_or_404(Property.objects.prefetch_related('media'), pk=pk, review_status='APPROVED', is_active=True)
    share_rel = property_obj.get_share_photo_url()
    share_photo_url = f"{request.scheme}://{request.get_host()}{share_rel}" if share_rel else ''
    detail_url = f"{request.scheme}://{request.get_host()}/property/{property_obj.pk}/"
    return render(request, 'property_preview.html', {
        'property': property_obj,
        'share_photo_url': share_photo_url,
        'detail_url': detail_url,
    })


def profile_view(request):
    if not request.user.is_authenticated:
        return redirect('/?login_required=1&next=/profile/')

    customer = getattr(request.user, 'customer_profile', None)
    owner = getattr(request.user, 'owner_profile', None)
    phone = (customer.phone if customer and customer.phone else '') or (owner.phone if owner and owner.phone else '')

    fav_count = FavoriteProperty.objects.filter(user=request.user).count()
    my_prop_count = Property.objects.filter(
        Q(posted_by=request.user) | Q(owners__user=request.user)
    ).distinct().count()

    return render(request, 'profile.html', {
        'profile_name': request.user.first_name or (customer.name if customer else '') or (owner.name if owner else '') or request.user.username,
        'profile_phone': phone,
        'customer': customer,
        'owner': owner,
        'fav_count': fav_count,
        'my_prop_count': my_prop_count,
        'bhk_choices': Customer.BHK_CHOICES,
        'tenant_types': Customer.TENANT_TYPES,
    })


# ================= OWNER / AGENT PORTAL ROUTINES =================

def owner_index(request):
    if not request.user.is_authenticated:
        return redirect('/?login_required=1&next=/owner/')

    properties = Property.objects.prefetch_related('media').filter(
        Q(posted_by=request.user) | Q(owners__user=request.user)
    ).distinct().order_by('-id')

    return render(request, 'owner_index.html', {'properties': properties})


def owner_add_property(request):
    if not request.user.is_authenticated:
        return redirect('/?login_required=1&next=/owner/add/')

    return render(request, 'owner_add_property.html', {
        'edit_property': None,
        'tenant_combo': 'ALL',
        'areas': get_all_areas(),
        'building_choices': Property.BUILDING_TYPE_CHOICES,
        'furnishing_choices': Property.PROPERTY_TYPE_CHOICES,
        'parking_choices': Property.PARKING_CHOICES,
    })


def owner_edit_property(request, pk):
    if not request.user.is_authenticated:
        return redirect(f'/?login_required=1&next=/owner/edit/{pk}/')

    prop = get_object_or_404(
        Property.objects.prefetch_related('media'),
        Q(posted_by=request.user) | Q(owners__user=request.user),
        pk=pk,
    )
    return render(request, 'owner_add_property.html', {
        'edit_property': prop,
        'tenant_combo': tenant_combo_from_property(prop),
        'areas': get_all_areas(),
        'building_choices': Property.BUILDING_TYPE_CHOICES,
        'furnishing_choices': Property.PROPERTY_TYPE_CHOICES,
        'parking_choices': Property.PARKING_CHOICES,
    })


@require_POST
def owner_save_property(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized', 'error': 'Please sign in first.'}, status=401)
    property_id = request.POST.get('property_id')
    existing = None
    if property_id:
        existing = get_object_or_404(
            Property, Q(posted_by=request.user) | Q(owners__user=request.user), pk=property_id
        )
    try:
        prop = save_listing(
            request.POST, request.FILES.getlist('files'), existing=existing,
            user=request.user, owner_profile=None, is_owner=True,
            favorite_photo=request.FILES.get('favorite_photo'),
        )
    except (PropertyInputError, ValidationError) as exc:
        return JsonResponse({'status': 'error', 'error': str(exc)}, status=400)
    ensure_owner_profile(request.user).properties.add(prop)
    return JsonResponse({'status': 'success', 'property_id': prop.id, 'review_status': prop.review_status})


@require_POST
def owner_delete_property(request, pk):
    if not request.user.is_authenticated:
        return redirect('/?login_required=1&next=/owner/')
    if request.method == 'POST':
        property_obj = get_object_or_404(
            Property,
            Q(posted_by=request.user) | Q(owners__user=request.user),
            pk=pk,
        )
        if property_obj.reel_video:
            property_obj.reel_video.delete(save=False)
        property_obj.delete()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success'})
    return redirect('owner_index')


@require_POST
def owner_delete_media(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized'}, status=401)
    if request.method == 'POST':
        media = get_object_or_404(PropertyMedia, pk=pk)
        prop = media.property
        is_allowed = (prop.posted_by_id == request.user.id) or prop.owners.filter(user=request.user).exists()
        if not is_allowed:
            return JsonResponse({'status': 'forbidden'}, status=403)
        was_cover = media.is_poster
        if media.file:
            media.file.delete(save=False)
        media.delete()
        if was_cover and prop.media.exists():
            next_cover = prop.media.first()
            next_cover.is_poster = True
            next_cover.save(update_fields=['is_poster'])
        reset_media_status(prop)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'}, status=400)


# ================= AUTHENTICATION & FAVORITES APIs =================

@require_POST
def api_login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            if not isinstance(data, dict):
                raise ValueError('JSON object required')
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON request.'}, status=400)
        identifier = (data.get('username') or '').strip()
        password = data.get('password') or ''

        user = authenticate(request, username=identifier, password=password)
        if user is None:
            cleaned_phone = clean_phone_number(identifier)
            if len(cleaned_phone) == 10:
                candidate_users = [
                    c.user for c in Customer.objects.select_related('user').filter(phone=cleaned_phone, user__isnull=False)
                ] + [
                    o.user for o in Owner.objects.select_related('user').filter(phone=cleaned_phone, user__isnull=False)
                ]
                for cand in candidate_users:
                    matched = authenticate(request, username=cand.username, password=password)
                    if matched is not None:
                        user = matched
                        break

        if user is not None:
            login(request, user)
            return JsonResponse({'status': 'success'})
        return JsonResponse({'status': 'error', 'message': 'Invalid username/mobile or password.'}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request.'}, status=400)


@require_POST
def api_register(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            if not isinstance(data, dict):
                raise ValueError('JSON object required')
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON request.'}, status=400)
        username = (data.get('username') or '').strip()
        password = data.get('password') or ''
        phone = clean_phone_number(data.get('phone', ''))
        bhk = (data.get('bhk') or '').strip()
        area = (data.get('area') or '').strip()
        tenant_type = (data.get('tenant_type') or '').strip()

        if not username or not password:
            return JsonResponse({'status': 'error', 'message': 'Username and password are required.'}, status=400)
        if len(phone) != 10:
            return JsonResponse({'status': 'error', 'message': 'Please enter a valid 10-digit mobile number.'}, status=400)
        try:
            validate_password(password, user=User(username=username))
        except ValidationError as exc:
            return JsonResponse({'status': 'error', 'message': ' '.join(exc.messages)}, status=400)
        if User.objects.filter(username__iexact=username).exists():
            return JsonResponse({'status': 'error', 'message': 'Username already exists.'}, status=400)
        if (Customer.objects.filter(phone=phone, user__isnull=False).exists() or
                Owner.objects.filter(phone=phone, user__isnull=False).exists()):
            return JsonResponse({'status': 'error', 'message': 'An account with this mobile number already exists.'}, status=400)

        user = User.objects.create_user(username=username, password=password, first_name=username)
        valid_bhk = bhk if bhk in dict(Customer.BHK_CHOICES) else ''
        valid_tenant = tenant_type if tenant_type in dict(Customer.TENANT_TYPES) else ''

        Customer.objects.create(
            user=user, phone=phone, name=username, bhk=valid_bhk,
            area=area, tenant_type=valid_tenant,
        )

        login(request, user)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error', 'message': 'Invalid request.'}, status=400)


@require_POST
def api_logout(request):
    logout(request)
    return redirect('home')


@require_POST
def toggle_favorite(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized'}, status=401)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            if not isinstance(data, dict):
                raise ValueError('JSON object required')
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON request.'}, status=400)
        property_obj = get_object_or_404(Property, id=data.get('property_id'), review_status='APPROVED', is_active=True)
        fav, created = FavoriteProperty.objects.get_or_create(user=request.user, property=property_obj)
        if not created:
            fav.delete()
            return JsonResponse({'status': 'removed'})
        return JsonResponse({'status': 'added'})
    return JsonResponse({'status': 'failed'}, status=400)


@require_POST
def api_update_profile(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized'}, status=401)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            if not isinstance(data, dict):
                raise ValueError('JSON object required')
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON request.'}, status=400)
        name = (data.get('name') or '').strip()
        phone = clean_phone_number(data.get('phone', ''))
        area = (data.get('area') or '').strip()
        bhk = (data.get('bhk') or '').strip()
        tenant_type = (data.get('tenant_type') or '').strip()

        if len(phone) != 10:
            return JsonResponse({'status': 'error', 'message': 'Please enter a valid 10-digit mobile number.'}, status=400)

        conflict = (Customer.objects.filter(phone=phone, user__isnull=False).exclude(user=request.user).exists() or
                    Owner.objects.filter(phone=phone, user__isnull=False).exclude(user=request.user).exists())
        if conflict:
            return JsonResponse({'status': 'error', 'message': 'Mobile number is already linked to another account.'}, status=400)
        request.user.first_name = name or request.user.username
        request.user.save()

        if hasattr(request.user, 'owner_profile'):
            prof = request.user.owner_profile
            prof.name = name or request.user.username
            prof.phone = phone
            prof.save()

        if hasattr(request.user, 'customer_profile'):
            prof = request.user.customer_profile
            prof.name = name or request.user.username
            prof.phone = phone
            prof.area = area
            prof.bhk = bhk if bhk in dict(Customer.BHK_CHOICES) else ''
            prof.tenant_type = tenant_type if tenant_type in dict(Customer.TENANT_TYPES) else ''
            prof.save()
        elif not hasattr(request.user, 'owner_profile'):
            Customer.objects.create(
                user=user if False else request.user,
                name=name or request.user.username,
                phone=phone,
                area=area,
                bhk=bhk if bhk in dict(Customer.BHK_CHOICES) else '',
                tenant_type=tenant_type if tenant_type in dict(Customer.TENANT_TYPES) else '',
            )
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'}, status=400)


# ================= PRIVATE SUPERUSER ADMIN DASHBOARD =================

@superuser_required
def admin_dashboard(request):
    properties = Property.objects.prefetch_related('media', 'owners').all()
    filters = {
        'q': request.GET.get('q', '').strip(),
        'date_from': request.GET.get('date_from', '').strip(),
        'date_to': request.GET.get('date_to', '').strip(),
        'bhk': [b.strip() for b in request.GET.getlist('bhk') if b.strip()],
        'area': request.GET.get('area', '').strip(),
        'price_min': request.GET.get('price_min', '').strip(),
        'price_max': request.GET.get('price_max', '').strip(),
    }
    if filters['q']:
        q_val = filters['q']
        properties = properties.filter(
            Q(property_name__icontains=q_val) |
            Q(project_name__icontains=q_val) |
            Q(area__icontains=q_val) |
            Q(location__icontains=q_val) |
            Q(description__icontains=q_val)
        )
    if filters['date_from']:
        d_from = parse_date_value(filters['date_from'])
        if d_from:
            properties = properties.filter(created_at__date__gte=d_from)
    if filters['date_to']:
        d_to = parse_date_value(filters['date_to'])
        if d_to:
            properties = properties.filter(created_at__date__lte=d_to)
    if filters['bhk']:
        bhk_val = re.escape(filters['bhk'])
        properties = properties.filter(property_name__iregex=rf'(^|\s){bhk_val}\s*bhk\b')
    if filters['area']:
        properties = properties.filter(area__iexact=filters['area'])
    if filters['price_min']:
        try:
            properties = properties.filter(price__gte=float(filters['price_min']))
        except ValueError:
            pass
    if filters['price_max']:
        try:
            properties = properties.filter(price__lte=float(filters['price_max']))
        except ValueError:
            pass

    sort_by = request.GET.get('sort', 'id').strip()
    sort_dir = request.GET.get('dir', 'desc').strip()
    allowed_sorts = {
        'id': 'id',
        'property_name': 'property_name',
        'project_name': 'project_name',
        'area': 'area',
        'location': 'location',
        'price': 'price',
        'created_at': 'created_at',
        'is_active': 'is_active',
        'review_status': 'review_status',
    }
    order_field = allowed_sorts.get(sort_by, 'id')
    if sort_dir == 'asc':
        properties = properties.order_by(order_field)
    else:
        properties = properties.order_by(f'-{order_field}')

    return render(request, 'dashboard.html', {
        'properties': properties,
        'filters': filters,
        'sort_by': sort_by,
        'sort_dir': sort_dir,
        'areas': get_all_areas(),
        'bhk_options': ['1', '1.5', '2', '2.5', '3', '4'],
        'all_owners': Owner.objects.all().order_by('-id'),
        'property_count': Property.objects.count(),
        'media_property_count': Property.objects.filter(media__isnull=False).distinct().count(),
        'customer_count': Customer.objects.count(),
        'owner_count': Owner.objects.count(),
        'pending_count': Property.objects.filter(review_status='PENDING').count(),
    })


@superuser_required
@require_POST
def toggle_property_active(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    prop.is_active = not prop.is_active
    prop.save(update_fields=['is_active'])
    return JsonResponse({'status': 'success', 'is_active': prop.is_active})


@superuser_required
@require_POST
def link_property_owner(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    try:
        data = json.loads(request.body) if request.content_type and 'application/json' in request.content_type else request.POST
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'error': 'Invalid request.'}, status=400)

    owner_id = str(data.get('owner_id') or '').strip()
    if owner_id:
        owner = get_object_or_404(Owner, pk=owner_id)
    else:
        phone = (data.get('phone') or '').strip()
        name = (data.get('name') or '').strip()
        if not phone or not phone.isdigit():
            return JsonResponse({'status': 'error', 'error': 'Enter a valid numeric phone number.'}, status=400)
        owner = Owner.objects.create(
            phone=phone,
            name=name,
            last_contacted=timezone.localdate(),
        )
    owner.properties.add(prop)
    return JsonResponse({
        'status': 'success',
        'owner': {
            'id': owner.id,
            'name': owner.name or 'Unnamed',
            'phone': owner.phone,
            'wa_phone': format_whatsapp_number(owner.phone),
        }
    })


def customer_queryset_from_filters(request):
    customers = Customer.objects.prefetch_related('liked_properties', 'areas').all()
    filters = {
        'phone': request.GET.get('phone', '').strip(),
        'name': request.GET.get('name', '').strip(),
        'area': request.GET.get('area', '').strip(),
        'tenant_type': request.GET.get('tenant_type', '').strip(),
        'bhk': [b.strip() for b in request.GET.getlist('bhk') if b.strip()],
        'person_count': request.GET.get('person_count', '').strip(),
        'furnishing_type': request.GET.get('furnishing_type', '').strip(),
        'customer_detail': request.GET.get('customer_detail', '').strip(),
        'last_contact_date': request.GET.get('last_contact_date', '').strip(),
        'created_range': request.GET.get('created_range', '').strip(),
        'q': request.GET.get('q', '').strip(),
    }
    if filters['q']:
        customers = customers.filter(
            Q(phone__icontains=filters['q']) | Q(name__icontains=filters['q']) |
            Q(area__icontains=filters['q']) | Q(customer_detail__icontains=filters['q']) |
            Q(budget__icontains=filters['q'])
        )
    if filters['phone']:
        customers = customers.filter(phone__icontains=filters['phone'])
    if filters['name']:
        customers = customers.filter(name__icontains=filters['name'])
    if filters['area']:
        customers = customers.filter(Q(area__icontains=filters['area']) | Q(areas__name__icontains=filters['area'])).distinct()
    if filters['tenant_type']:
        customers = customers.filter(tenant_type=filters['tenant_type'])
    if filters['bhk']:
        bhk_q = Q()
        for b_val in filters['bhk']:
            bhk_q |= Q(bhk__icontains=b_val)
        customers = customers.filter(bhk_q)
    if filters['person_count']:
        customers = customers.filter(person_count=safe_int(filters['person_count']))
    if filters['furnishing_type']:
        customers = customers.filter(furnishing_type=filters['furnishing_type'])
    if filters['customer_detail']:
        customers = customers.filter(customer_detail__icontains=filters['customer_detail'])
    if filters['last_contact_date']:
        parsed_date = parse_date_value(filters['last_contact_date'])
        if parsed_date:
            customers = customers.filter(last_contact_date=parsed_date)
    if filters['created_range']:
        today = timezone.localdate()
        if filters['created_range'] == 'today':
            customers = customers.filter(created_at__date=today)
        elif filters['created_range'] == 'week':
            customers = customers.filter(created_at__date__gte=today - timedelta(days=7))
        elif filters['created_range'] == 'month':
            customers = customers.filter(created_at__date__gte=today - timedelta(days=30))

    sort_by = request.GET.get('sort', 'id').strip()
    sort_dir = request.GET.get('dir', 'desc').strip()
    allowed_sorts = {
        'id': 'id',
        'name': 'name',
        'tenant_type': 'tenant_type',
        'source': 'source',
        'bhk': 'bhk',
        'budget': 'budget',
        'furnishing_type': 'furnishing_type',
        'area': 'area',
        'person_count': 'person_count',
        'last_contact_date': 'last_contact_date',
        'updated_at': 'updated_at',
        'is_active': 'is_active',
    }
    order_field = allowed_sorts.get(sort_by, 'id')
    if sort_dir == 'asc':
        customers = customers.order_by(order_field)
    else:
        customers = customers.order_by(f'-{order_field}')
    return customers, filters


def owner_queryset_from_filters(request):
    owners = Owner.objects.prefetch_related('properties').all()
    filters = {
        'phone': request.GET.get('phone', '').strip(),
        'name': request.GET.get('name', '').strip(),
        'location_link': request.GET.get('location_link', '').strip(),
        'bhk_type': request.GET.get('bhk_type', '').strip(),
        'last_contacted': request.GET.get('last_contacted', '').strip(),
        'property': request.GET.get('property', '').strip(),
        'q': request.GET.get('q', '').strip(),
    }
    if filters['q']:
        owners = owners.filter(
            Q(phone__icontains=filters['q']) | Q(name__icontains=filters['q']) |
            Q(address__icontains=filters['q']) | Q(project_name__icontains=filters['q']) |
            Q(location_link__icontains=filters['q']) | Q(properties__property_name__icontains=filters['q'])
        ).distinct()
    if filters['phone']:
        owners = owners.filter(phone__icontains=filters['phone'])
    if filters['name']:
        owners = owners.filter(name__icontains=filters['name'])
    if filters['location_link']:
        owners = owners.filter(location_link__icontains=filters['location_link'])
    if filters['bhk_type']:
        owners = owners.filter(bhk_type=filters['bhk_type'])
    if filters['last_contacted']:
        parsed_date = parse_date_value(filters['last_contacted'])
        if parsed_date:
            owners = owners.filter(last_contacted=parsed_date)
    if filters['property']:
        owners = owners.filter(properties__id=filters['property'])

    sort_by = request.GET.get('sort', 'id').strip()
    sort_dir = request.GET.get('dir', 'desc').strip()
    allowed_sorts = {
        'id': 'id',
        'name': 'name',
        'address': 'address',
        'project_name': 'project_name',
        'last_contacted': 'last_contacted',
        'is_active': 'is_active',
    }
    order_field = allowed_sorts.get(sort_by, 'id')
    if sort_dir == 'asc':
        owners = owners.order_by(order_field)
    else:
        owners = owners.order_by(f'-{order_field}')
    return owners, filters


@superuser_required
def customer_dashboard(request):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        if action == 'delete_selected':
            ids = request.POST.getlist('selected_ids')
            Customer.objects.filter(id__in=ids).delete()
            if is_ajax:
                return JsonResponse({'status': 'success', 'deleted_ids': ids})
            messages.success(request, f'Deleted {len(ids)} customer(s).')
            return redirect('customer_dashboard')
        if action == 'import_csv':
            csv_file = request.FILES.get('csv_file')
            if csv_file:
                try:
                    content = csv_file.read(5 * 1024 * 1024 + 1)
                    if len(content) > 5 * 1024 * 1024:
                        raise ValueError('CSV must be smaller than 5 MB.')
                    rows = list(csv.DictReader(io.StringIO(content.decode('utf-8-sig'))))
                except (ValueError, UnicodeDecodeError, csv.Error) as exc:
                    messages.error(request, f'Could not read CSV: {exc}')
                    return redirect(request.path)
                imported = 0
                for row in rows:
                    phone = (row.get('number') or row.get('phone') or '').strip()
                    if not phone:
                        continue
                    crm_customer = Customer.objects.filter(phone=phone, user__isnull=True).first()
                    defaults = {
                        'name': (row.get('name') or '').strip(),
                        'area': (row.get('area') or row.get('areas') or '').strip(),
                        'tenant_type': (row.get('tenant_type') or '').strip(),
                        'bhk': (row.get('bhk') or '').upper().replace(' ', '') if (row.get('bhk') or '').lower() == '1room' else (row.get('bhk') or '').strip(),
                        'budget': (row.get('budget') or '').strip(),
                        'person_count': safe_int(row.get('person_count')),
                        'furnishing_type': (row.get('furnishing_type') or '').strip(),
                        'customer_detail': (row.get('customer_detail') or row.get('customer') or '').strip(),
                        'possession_date': parse_date_value(row.get('possession_date')),
                        'source': (row.get('source') or '').strip(),
                        'last_contact_date': parse_date_value(row.get('last_contact_date')) or timezone.localdate(),
                    }
                    if crm_customer:
                        for field, value in defaults.items():
                            setattr(crm_customer, field, value)
                        crm_customer.save()
                    else:
                        Customer.objects.create(phone=phone, **defaults)
                    imported += 1
                messages.success(request, f'Imported {imported} customer(s) from CSV.')
            return redirect('customer_dashboard')

        phone = (request.POST.get('phone') or '').strip()
        if not phone or len(phone) > 20:
            if is_ajax:
                return JsonResponse({'status': 'error', 'error': 'Please enter a valid phone number.'}, status=400)
            messages.error(request, 'Please enter a valid phone number.')
            return redirect('customer_dashboard')

        customer_id = request.POST.get('customer_id')
        raw_area_names = [a.strip() for a in request.POST.getlist('area_names') if a.strip()]
        if not raw_area_names:
            raw_area_names = [a.strip() for a in (request.POST.get('area') or '').split(',') if a.strip()]
        area_objs = []
        clean_area_names = []
        seen_lower = set()
        for single_area in raw_area_names:
            if len(single_area) <= 100 and single_area.lower() not in seen_lower:
                seen_lower.add(single_area.lower())
                area_obj = Area.objects.filter(name__iexact=single_area).first()
                if not area_obj:
                    area_obj = Area.objects.create(name=single_area)
                area_objs.append(area_obj)
                clean_area_names.append(area_obj.name)
        area_val = ', '.join(clean_area_names)

        last_contact = parse_date_value(request.POST.get('last_contact_date'))
        if not customer_id and last_contact is None:
            last_contact = timezone.localdate()

        data = {
            'phone': phone,
            'name': (request.POST.get('name') or '').strip(),
            'area': area_val,
            'tenant_type': (request.POST.get('tenant_type') or '').strip(),
            'bhk': ', '.join(b.strip() for b in request.POST.getlist('bhk') if b.strip()),
            'budget': (request.POST.get('budget') or '').strip(),
            'person_count': safe_int(request.POST.get('person_count')),
            'furnishing_type': (request.POST.get('furnishing_type') or '').strip(),
            'customer_detail': (request.POST.get('customer_detail') or '').strip(),
            'possession_date': parse_date_value(request.POST.get('possession_date')),
            'source': (request.POST.get('source') or '').strip(),
            'last_contact_date': last_contact,
        }
        if customer_id:
            customer = get_object_or_404(Customer, id=customer_id)
            for key, value in data.items():
                setattr(customer, key, value)
            customer.save()
            msg = 'Customer updated successfully.'
        else:
            customer = Customer.objects.create(**data)
            msg = 'Customer added successfully.'
        customer.areas.set(area_objs)
        liked_ids = [pid for pid in request.POST.getlist('liked_properties') if str(pid).isdigit()]
        customer.liked_properties.set(liked_ids)
        if is_ajax:
            return JsonResponse({'status': 'success', 'message': msg, 'customer_id': customer.id})
        messages.success(request, msg)
        return redirect('customer_dashboard')

    customers, filters = customer_queryset_from_filters(request)
    edit_customer = Customer.objects.prefetch_related('liked_properties', 'areas').filter(id=request.GET.get('edit')).first() if request.GET.get('edit') else None
    selected_areas_list = edit_customer.get_area_names() if edit_customer else []
    selected_liked_ids = list(edit_customer.liked_properties.values_list('id', flat=True)) if edit_customer else []
    selected_bhk_list = [b.strip() for b in edit_customer.bhk.split(',') if b.strip()] if (edit_customer and edit_customer.bhk) else []
    per_page = get_per_page(request)
    page_obj = Paginator(customers, per_page).get_page(request.GET.get('page'))
    active_properties = Property.objects.filter(is_active=True, review_status='APPROVED').order_by('-id')
    return render(request, 'customers.html', {
        'page_obj': page_obj,
        'filters': filters,
        'per_page': per_page,
        'edit_customer': edit_customer,
        'selected_liked_ids': selected_liked_ids,
        'selected_areas_list': selected_areas_list,
        'selected_bhk_list': selected_bhk_list,
        'active_properties': active_properties,
        'areas': get_all_areas(),
        'today_str': timezone.localdate().strftime('%Y-%m-%d'),
        'sort_by': request.GET.get('sort', 'id'),
        'sort_dir': request.GET.get('dir', 'desc'),
        'tenant_types': Customer.TENANT_TYPES,
        'bhk_choices': Customer.BHK_CHOICES,
        'furnishing_choices': Customer.FURNISHING,
        'source_choices': Customer.SOURCE_CHOICES,
    })


@superuser_required
@require_POST
def toggle_customer_active(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    customer.is_active = not customer.is_active
    customer.save(update_fields=['is_active'])
    return JsonResponse({'status': 'success', 'is_active': customer.is_active})


@superuser_required
@require_POST
def update_customer_liked_properties(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'error': 'Invalid JSON.'}, status=400)
    action = data.get('action')
    prop_id = data.get('property_id')
    prop = get_object_or_404(Property, pk=prop_id)
    if action == 'remove':
        customer.liked_properties.remove(prop)
    else:
        customer.liked_properties.add(prop)
    liked = [{'id': p.id, 'title': p.property_name, 'price': str(int(p.price))} for p in customer.liked_properties.all()]
    return JsonResponse({'status': 'success', 'liked_properties': liked})


@superuser_required
def owner_dashboard(request):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        if action == 'delete_selected':
            ids = request.POST.getlist('selected_ids')
            Owner.objects.filter(id__in=ids).delete()
            if is_ajax:
                return JsonResponse({'status': 'success', 'deleted_ids': ids})
            messages.success(request, f'Deleted {len(ids)} owner(s).')
            return redirect('owner_dashboard')

        phone = (request.POST.get('phone') or '').strip()
        if not phone or not phone.isdigit() or len(phone) > 20:
            err = 'Please enter a valid numeric mobile number (digits only).'
            if is_ajax:
                return JsonResponse({'status': 'error', 'error': err}, status=400)
            messages.error(request, err)
            return redirect('owner_dashboard')

        owner_id = request.POST.get('owner_id')
        # Explicit admin account assignment: phone matching alone is not authentication.
        linked_user_id = (request.POST.get('linked_user') or '').strip()
        linked_user = None
        if linked_user_id:
            linked_user = User.objects.filter(pk=int(linked_user_id), is_superuser=False, is_active=True).first() if linked_user_id.isdigit() else None
            if not linked_user:
                err = 'Select an active customer/owner account to link.'
                if is_ajax:
                    return JsonResponse({'status': 'error', 'error': err}, status=400)
                messages.error(request, err)
                return redirect('owner_dashboard')
            conflicting = Owner.objects.filter(user=linked_user)
            if owner_id:
                conflicting = conflicting.exclude(pk=owner_id)
            if conflicting.exists():
                err = 'That account already has an Owner profile. Edit that profile instead.'
                if is_ajax:
                    return JsonResponse({'status': 'error', 'error': err}, status=400)
                messages.error(request, err)
                return redirect('owner_dashboard')

        last_contacted = parse_date_value(request.POST.get('last_contacted'))
        if not owner_id and last_contacted is None:
            last_contacted = timezone.localdate()

        data = {
            'phone': phone,
            'name': (request.POST.get('name') or '').strip(),
            'address': (request.POST.get('address') or '').strip(),
            'project_name': (request.POST.get('project_name') or '').strip(),
            'location_link': (request.POST.get('location_link') or '').strip(),
            'bhk_type': (request.POST.get('bhk_type') or '').strip(),
            'description': (request.POST.get('description') or '').strip(),
            'last_contacted': last_contacted,
        }
        if owner_id:
            owner = get_object_or_404(Owner, id=owner_id)
            for key, value in data.items():
                setattr(owner, key, value)
            owner.save()
            msg = 'Owner updated successfully.'
        else:
            owner = Owner.objects.create(**data)
            msg = 'Owner added successfully.'
        # Link only after all validation has succeeded.
        owner.user = linked_user
        owner.save(update_fields=['user'])
        prop_ids = [pid for pid in request.POST.getlist('properties') if str(pid).isdigit()]
        owner.properties.set(prop_ids)
        if is_ajax:
            return JsonResponse({'status': 'success', 'message': msg, 'owner_id': owner.id})
        messages.success(request, msg)
        return redirect('owner_dashboard')

    owners, filters = owner_queryset_from_filters(request)
    edit_owner = Owner.objects.filter(id=request.GET.get('edit')).first() if request.GET.get('edit') else None
    selected_property_ids = list(edit_owner.properties.values_list('id', flat=True)) if edit_owner else []
    per_page = get_per_page(request)
    page_obj = Paginator(owners, per_page).get_page(request.GET.get('page'))
    return render(request, 'owners.html', {
        'page_obj': page_obj,
        'filters': filters,
        'per_page': per_page,
        'edit_owner': edit_owner,
        'today_str': timezone.localdate().strftime('%Y-%m-%d'),
        'sort_by': request.GET.get('sort', 'id'),
        'sort_dir': request.GET.get('dir', 'desc'),
        'properties': Property.objects.all().order_by('-id'),
        'selected_property_ids': selected_property_ids,
        'bhk_choices': Owner.BHK_CHOICES,
        'linked_accounts': User.objects.filter(is_superuser=False, is_active=True).order_by('username'),
    })


@superuser_required
@require_POST
def toggle_owner_active(request, pk):
    owner = get_object_or_404(Owner, pk=pk)
    owner.is_active = not owner.is_active
    owner.save(update_fields=['is_active'])
    return JsonResponse({'status': 'success', 'is_active': owner.is_active})


@superuser_required
@require_POST
def update_owner_properties(request, pk):
    owner = get_object_or_404(Owner, pk=pk)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'error': 'Invalid JSON.'}, status=400)
    action = data.get('action')
    prop = get_object_or_404(Property, pk=data.get('property_id'))
    if action == 'remove':
        owner.properties.remove(prop)
    else:
        owner.properties.add(prop)
    props = [{'id': p.id, 'title': p.property_name, 'area': p.area} for p in owner.properties.all()]
    return JsonResponse({'status': 'success', 'properties': props})


@superuser_required
@require_POST
def delete_customer(request, pk):
    get_object_or_404(Customer, pk=pk).delete()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    return redirect('customer_dashboard')


@superuser_required
@require_POST
def delete_owner(request, pk):
    get_object_or_404(Owner, pk=pk).delete()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    return redirect('owner_dashboard')


@superuser_required
def customer_demo_csv(request):
    rows = [
        ['number', 'name', 'area', 'tenant_type', 'bhk', 'budget', 'person_count', 'furnishing_type', 'customer_detail', 'source', 'last_contact_date'],
        ['9876543210', 'Amit Shah', 'Andheri West', 'FAMILY', '2', '20-25 k', '4', 'SEMI', 'Needs parking and lift near metro.', 'INSTA', '2026-06-20'],
        ['+919123456780', 'Priya Nair', 'Powai', 'BACHELOR_GIRLS', '1.5', '15-20 k', '2', 'FULL', 'Prefers furnished flat with wifi.', '99ACRES', '2026-06-22'],
        ['9988776655', 'Rahul Mehta', 'Bandra', 'BACHELOR_BOYS', '1ROOM', '8-12 k', '1', 'UNFURNISHED', 'Looking for budget room close to office.', 'FACEBOOK', '2026-06-25'],
    ]
    return csv_response('customer_demo.csv', rows)


@superuser_required
def owner_demo_csv(request):
    rows = [
        ['number', 'name', 'location_link', 'bhk_type', 'last_contacted', 'properties'],
        ['9876501234', 'Sunita Kapoor', 'https://maps.google.com/?q=Andheri+West', '2', '2026-06-21', ''],
        ['9123409876', 'Vikram Jain', 'https://maps.google.com/?q=Powai', '1', '2026-06-24', ''],
        ['9988701122', 'Neha Rao', 'https://maps.google.com/?q=Bandra', '3', '2026-06-26', ''],
    ]
    return csv_response('owner_demo.csv', rows)


@superuser_required
def export_customers_csv(request):
    customers, _ = customer_queryset_from_filters(request)
    rows = [['number', 'name', 'area', 'tenant_type', 'bhk', 'budget', 'person_count', 'furnishing_type', 'customer_detail', 'source', 'last_contact_date']]
    for c in customers:
        rows.append([c.phone, c.name, c.area, c.tenant_type, c.bhk, c.budget, c.person_count, c.furnishing_type, c.customer_detail, c.source, c.last_contact_date or ''])
    return csv_response('customers_export.csv', rows)


@superuser_required
def export_owners_csv(request):
    owners, _ = owner_queryset_from_filters(request)
    rows = [['number', 'name', 'address', 'project_name', 'location_link', 'description', 'last_contacted', 'properties']]
    for o in owners:
        rows.append([o.phone, o.name, o.address, o.project_name, o.location_link, o.description, o.last_contacted or '', '|'.join(o.properties.values_list('property_name', flat=True))])
    return csv_response('owners_export.csv', rows)


def csv_response(filename, rows):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    csv.writer(response).writerows(rows)
    return response


# Shared form for admin and owner. The same template, field names, and save service
# are used by both roles so new UI fields cannot drift between portals.
@superuser_required
def admin_add_property(request):
    return render(request, 'owner_add_property.html', {
        'admin_mode': True, 'edit_property': None, 'tenant_combo': 'ALL',
        'areas': get_all_areas(),
        'building_choices': Property.BUILDING_TYPE_CHOICES,
        'furnishing_choices': Property.PROPERTY_TYPE_CHOICES,
        'parking_choices': Property.PARKING_CHOICES,
    })


@superuser_required
def admin_edit_property(request, pk):
    prop = get_object_or_404(Property.objects.prefetch_related('media'), pk=pk)
    return render(request, 'owner_add_property.html', {
        'admin_mode': True, 'edit_property': prop,
        'tenant_combo': tenant_combo_from_property(prop),
        'areas': get_all_areas(),
        'building_choices': Property.BUILDING_TYPE_CHOICES,
        'furnishing_choices': Property.PROPERTY_TYPE_CHOICES,
        'parking_choices': Property.PARKING_CHOICES,
    })


@superuser_required
@require_POST
def save_property(request):
    property_id = request.POST.get('property_id')
    existing = get_object_or_404(Property, pk=property_id) if property_id else None
    try:
        prop = save_listing(request.POST, request.FILES.getlist('files'), existing=existing, favorite_photo=request.FILES.get('favorite_photo'))
    except (PropertyInputError, ValidationError) as exc:
        return JsonResponse({'status': 'error', 'error': str(exc)}, status=400)
    return JsonResponse({'status': 'success', 'property_id': prop.id})


@superuser_required
@require_POST
def review_property(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    action = request.POST.get('action')
    if action not in ('APPROVED', 'REJECTED', 'PENDING'):
        return JsonResponse({'error': 'Invalid review decision'}, status=400)
    prop.review_status = action
    prop.reviewed_at = timezone.now() if action != 'PENDING' else None
    prop.reviewed_by = request.user if action != 'PENDING' else None
    prop.save(update_fields=['review_status', 'reviewed_at', 'reviewed_by'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'review_status': prop.review_status, 'display': prop.get_review_status_display()})
    messages.success(request, f'{prop.property_name}: {prop.get_review_status_display()}')
    return redirect('admin_dashboard')


@superuser_required
@require_POST
def delete_property(request, pk):
    property_obj = get_object_or_404(Property, pk=pk)
    if property_obj.reel_video:
        property_obj.reel_video.delete(save=False)
    property_obj.delete()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    return redirect('admin_dashboard')


@superuser_required
def get_property(request, pk):
    try:
        property_obj = Property.objects.prefetch_related('media').get(pk=pk)
        media_data = [{"id": m.id, "url": m.file.url, "type": m.media_type, "is_poster": m.is_poster} for m in property_obj.media.all()]
        return JsonResponse({
            "id": property_obj.id, "property_name": property_obj.property_name,
            "project_name": property_obj.project_name, "area": property_obj.area,
            "location": property_obj.location, "price": str(property_obj.price), "deposit": str(property_obj.deposit),
            "brokerage": property_obj.brokerage, "available_from": property_obj.available_from.isoformat() if property_obj.available_from else "",
            "type": property_obj.type, "building_type": property_obj.building_type,
            "description": property_obj.description, "suitable_for_family": property_obj.suitable_for_family,
            "suitable_for_bachelors_boys": property_obj.suitable_for_bachelors_boys,
            "suitable_for_bachelors_girls": property_obj.suitable_for_bachelors_girls,
            "has_lift": property_obj.has_lift, "property_floor": property_obj.property_floor,
            "total_floors": property_obj.total_floors, "parking_type": property_obj.parking_type,
            "sofa_count": property_obj.sofa_count, "wardrobe_count": property_obj.wardrobe_count,
            "geyser_count": property_obj.geyser_count, "ac_count": property_obj.ac_count, "bed_count": property_obj.bed_count,
            "has_modular_kitchen": property_obj.has_modular_kitchen, "has_fridge": property_obj.has_fridge,
            "has_tv": property_obj.has_tv, "has_washing_machine": property_obj.has_washing_machine,
            "has_wifi": property_obj.has_wifi, "has_gas_line": property_obj.has_gas_line, "media": media_data
        })
    except Property.DoesNotExist:
        return JsonResponse({"error": "Listing details not found"}, status=404)


@superuser_required
@require_POST
def delete_media(request, pk):
    if request.method == 'POST':
        media = get_object_or_404(PropertyMedia, pk=pk)
        property_obj = media.property
        was_cover = media.is_poster
        if media.file:
            media.file.delete(save=False)
        media.delete()
        if was_cover and property_obj.media.exists():
            next_cover = property_obj.media.first()
            next_cover.is_poster = True
            next_cover.save(update_fields=['is_poster'])
        reset_media_status(property_obj)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'}, status=400)