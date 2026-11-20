Here are all the **updated existing files** and **new files** with every requested change implemented cleanly.

### Summary of Changes Made
1. **Tailwind CSS Load & Flicker Fix (`index.html`, `property_detail.html`, `profile.html`, `owner_index.html`, `owner_add_property.html`)**:
   * Defined `window.tailwind.config` **before** loading `https://cdn.tailwindcss.com` (official Play CDN requirement so custom colors/dark mode never get missed).
   * Added a `MutationObserver` watching `<head>` for Tailwind's generated `--tw-` stylesheet + `load` listener + 450ms safety fallback so the page never flashes unstyled or gets stuck hidden.
2. **First-Time Login Popup + Register Toggle + Detail Gate (`index.html`, `views.py`)**:
   * Opens automatically **once per session** (`sessionStorage`) for guests on `index.html`, and can be closed freely (`X` / *"Browse without signing in"*).
   * **Login** supports **Username or 10-digit Mobile Number** + **Password** (with show/hide toggle), plus bottom text `"Not registered yet? Register"`.
   * **Register** includes mandatory **Username**, **Mobile**, **Password**, plus **optional** **BHK**, **Area**, and **Bachelor / Family Type** fields.
   * Clicking any property card (or accessing `/property/<id>/` directly) while logged out prompts login and redirects straight to that property upon signing in.
   * Removed the **Add Property** option from the user screen (`index.html`).
3. **Dedicated Profile Page (`profile.html`, `/profile/`)**:
   * Replaced the profile popup modal with a proper full page (`profile.html`) for editing profile & preferences, viewing saved properties, logging out, and a prominent **"Owner / Agent Login"** button that opens the Owner/Agent page directly (`/owner/`).
4. **Owner / Agent Portal (`owner_index.html` & `owner_add_property.html`)**:
   * **`owner_index.html` (`/owner/`)**: Matches the user Explore UI, titled **"My Properties"**, with bottom/header nav for **My Properties**, **Add**, and **Profile** (plus a link back to Tenant Explore). Lists only that user's properties with View, Edit, and Delete actions.
   * **`owner_add_property.html` (`/owner/add/`, `/owner/edit/<id>/`)**: Replaces redirecting to `/admn/`. Starts with **"Are you an Owner or Agent?"** selection, adds **Property Type** (`House`, `Flat`, `Bungalow`, `Tenement`), **Targeted Tenant** in-section dropdown, **Total Floors / Your Floor**, **Parking Space (Yes/No)** toggle, interactive **stepper counters**, and **clickable amenity cards**.
5. **In-Section Filters & Dropdowns**:
   * Replaced native OS `<select>` popups in the filter sheet (`index.html` & `owner_index.html`) and custom dropdowns (`owner_add_property.html`) with **in-section pill selectors and expandable in-section lists** so nothing pops out or overflows sections.

---

### 1. `models.py`
```python
from django.db import models
from django.contrib.auth.models import User


class Property(models.Model):
    PROPERTY_TYPE_CHOICES = [
        ('FULL', 'Full Furnished'),
        ('SEMI', 'Semi Furnished'),
        ('UNFURNISHED', 'Unfurnished'),
    ]
    BUILDING_TYPE_CHOICES = [
        ('HOUSE', 'House'),
        ('FLAT', 'Flat'),
        ('BUNGLOW', 'Bungalow'),
        ('TENNAMENT', 'Tenement'),
    ]
    POSTER_ROLE_CHOICES = [
        ('OWNER', 'Owner'),
        ('AGENT', 'Agent'),
    ]
    REEL_STATUS_CHOICES = [
        ('NO_MEDIA', 'No Media'),
        ('NOT_GENERATED', 'Not Generated'),
        ('QUEUED', 'Queued'),
        ('PROCESSING', 'Processing'),
        ('READY', 'Ready'),
    ]
    PARKING_CHOICES = [
        ('NONE', 'None'),
        ('TWO_WHEELER', 'Two Wheeler Only'),
        ('FOUR_WHEELER', 'Four Wheeler Only'),
        ('BOTH', 'Both (Two & Four Wheeler)'),
    ]

    property_name = models.CharField(max_length=255)
    area = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    type = models.CharField(max_length=20, choices=PROPERTY_TYPE_CHOICES)
    building_type = models.CharField(max_length=20, choices=BUILDING_TYPE_CHOICES, default='FLAT')
    posted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='posted_properties')
    poster_role = models.CharField(max_length=10, choices=POSTER_ROLE_CHOICES, blank=True, default='')

    price = models.DecimalField(max_digits=10, decimal_places=2)
    deposit = models.DecimalField(max_digits=10, decimal_places=2)
    brokerage = models.CharField(max_length=50)
    description = models.TextField()
    suitable_for_family = models.BooleanField(default=True)
    suitable_for_bachelors_boys = models.BooleanField(default=True)
    suitable_for_bachelors_girls = models.BooleanField(default=True)
    has_lift = models.BooleanField(default=False)
    property_floor = models.CharField(max_length=50, blank=True, default="")
    total_floors = models.CharField(max_length=50, blank=True, default="")
    parking_type = models.CharField(max_length=30, choices=PARKING_CHOICES, default='NONE')
    sofa_count = models.IntegerField(default=0)
    wardrobe_count = models.IntegerField(default=0)
    geyser_count = models.IntegerField(default=0)
    ac_count = models.IntegerField(default=0)
    bed_count = models.IntegerField(default=0)
    has_modular_kitchen = models.BooleanField(default=False)
    has_fridge = models.BooleanField(default=False)
    has_tv = models.BooleanField(default=False)
    has_washing_machine = models.BooleanField(default=False)
    has_wifi = models.BooleanField(default=False)
    reel_video = models.FileField(upload_to='reels/', blank=True, null=True)
    reel_status = models.CharField(max_length=20, choices=REEL_STATUS_CHOICES, default='NO_MEDIA')
    reel_pid = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_tenant_label(self):
        allowed = []
        if self.suitable_for_family:
            allowed.append("Family")
        bachelors = []
        if self.suitable_for_bachelors_boys:
            bachelors.append("Boys")
        if self.suitable_for_bachelors_girls:
            bachelors.append("Girls")
        if bachelors:
            allowed.append(f"Bachelors ({'/'.join(bachelors)})")
        return " / ".join(allowed) if allowed else "None Specified"

    def __str__(self):
        return self.property_name


class PropertyMedia(models.Model):
    MEDIA_TYPE = [('IMAGE', 'Image'), ('VIDEO', 'Video')]
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='media')
    file = models.FileField(upload_to='properties/')
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE)
    is_poster = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.is_poster:
            PropertyMedia.objects.filter(property=self.property, is_poster=True).exclude(id=self.id).update(is_poster=False)
        super().save(*args, **kwargs)


class Customer(models.Model):
    TENANT_TYPES = [('FAMILY', 'Family'), ('BACHELOR_BOYS', 'Bachelor Boys'), ('BACHELOR_GIRLS', 'Bachelor Girls')]
    FURNISHING = [('FULL', 'Full'), ('SEMI', 'Semi'), ('UNFURNISHED', 'Unfurnished')]
    BHK_CHOICES = [('1ROOM', '1 Room'), ('1', '1 BHK'), ('2', '2 BHK'), ('3', '3 BHK')]

    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='customer_profile')
    name = models.CharField(max_length=100, blank=True, default="")
    phone = models.CharField(max_length=10)
    area = models.CharField(max_length=100, blank=True, default="")
    tenant_type = models.CharField(max_length=20, choices=TENANT_TYPES, blank=True, default="")
    bhk = models.CharField(max_length=10, choices=BHK_CHOICES, blank=True, default="")
    person_count = models.IntegerField(default=0)
    furnishing_type = models.CharField(max_length=20, choices=FURNISHING, blank=True, default="")
    customer_detail = models.TextField(blank=True, default="")
    last_contact_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name or self.phone


class Owner(models.Model):
    BHK_CHOICES = [('1ROOM', '1 Room'), ('1', '1 BHK'), ('2', '2 BHK'), ('3', '3 BHK')]

    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='owner_profile')
    name = models.CharField(max_length=100, blank=True, default="")
    phone = models.CharField(max_length=10)
    location_link = models.URLField(blank=True, default="")
    bhk_type = models.CharField(max_length=10, choices=BHK_CHOICES, blank=True, default="")
    last_contacted = models.DateField(null=True, blank=True)
    properties = models.ManyToManyField(Property, related_name="owners", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name or self.phone


class FavoriteProperty(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'property')

    def __str__(self):
        return f"{self.user.username} -> {self.property.property_name}"
```

---

### 2. `urls.py`
```python
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('property/<int:pk>/', views.property_detail, name='property_detail'),
    path('profile/', views.profile_view, name='profile'),

    # Owner / Agent Portal Routes
    path('owner/', views.owner_index, name='owner_index'),
    path('owner/add/', views.owner_add_property, name='owner_add_property'),
    path('owner/edit/<int:pk>/', views.owner_edit_property, name='owner_edit_property'),
    path('owner/save/', views.owner_save_property, name='owner_save_property'),
    path('owner/delete/<int:pk>/', views.owner_delete_property, name='owner_delete_property'),
    path('owner/media/delete/<int:pk>/', views.owner_delete_media, name='owner_delete_media'),

    # Auth & Favorites Routes
    path('api/auth/login/', views.api_login, name='api_login'),
    path('api/auth/register/', views.api_register, name='api_register'),
    path('api/auth/logout/', views.api_logout, name='api_logout'),
    path('api/favorite/toggle/', views.toggle_favorite, name='toggle_favorite'),
    path('api/auth/profile/update/', views.api_update_profile, name='api_update_profile'),

    # Admin Portal
    path('admn/', views.admin_dashboard, name='admin_dashboard'),
    path('admn/save/', views.save_property, name='save_property'),
    path('admn/delete/<int:pk>/', views.delete_property, name='delete_property'),
    path('admn/get/<int:pk>/', views.get_property, name='get_property'),
    path('admn/media/delete/<int:pk>/', views.delete_media, name='delete_media'),

    # Customer & Owner CRM Routes
    path('admn/customers/', views.customer_dashboard, name='customer_dashboard'),
    path('admn/customers/delete/<int:pk>/', views.delete_customer, name='delete_customer'),
    path('admn/customers/demo-csv/', views.customer_demo_csv, name='customer_demo_csv'),
    path('admn/customers/export-csv/', views.export_customers_csv, name='export_customers_csv'),
    path('admn/owners/', views.owner_dashboard, name='owner_dashboard'),
    path('admn/owners/delete/<int:pk>/', views.delete_owner, name='delete_owner'),
    path('admn/owners/demo-csv/', views.owner_demo_csv, name='owner_demo_csv'),
    path('admn/owners/export-csv/', views.export_owners_csv, name='export_owners_csv'),

    # Reel Endpoints
    path('generate-reel/<int:property_id>/', views.generate_reel, name='generate_reel'),
    path('stop-reel/<int:property_id>/', views.stop_reel, name='stop_reel'),
    path('check-reel-status/<int:property_id>/', views.check_reel_status, name='check_reel_status'),
]
```

---

### 3. `views.py`
```python
import json
import csv
import io
import subprocess
import sys
import os
import signal
from datetime import datetime
from urllib.parse import quote

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User

from .models import Customer, Owner, Property, PropertyMedia, FavoriteProperty


# ================= CRITICAL SYSTEM 404 HANDLER =================

def custom_404(request, exception=None):
    return render(request, '404.html', status=404)


# ================= HELPERS =================

def clean_phone_number(value):
    digits = ''.join(ch for ch in (value or '') if ch.isdigit())
    if len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    return digits[-10:] if len(digits) >= 10 else digits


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


def get_user_phone(user):
    if hasattr(user, 'customer_profile') and user.customer_profile.phone:
        return user.customer_profile.phone
    if hasattr(user, 'owner_profile') and user.owner_profile.phone:
        return user.owner_profile.phone
    return ''


def ensure_owner_profile(user):
    owner = getattr(user, 'owner_profile', None)
    if owner is None:
        owner = Owner.objects.create(
            user=user,
            name=user.first_name or user.username,
            phone=get_user_phone(user),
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


# ================= ON-DEMAND REEL PROCESS =================

def generate_reel(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)

    if not property_obj.media.exists():
        return JsonResponse({
            "status": "failed",
            "message": "Please upload media files to your property listing before generating a reel."
        }, status=400)

    if property_obj.media.filter(media_type='VIDEO').exists():
        return JsonResponse({
            "status": "failed",
            "message": "Video files are not supported. Please upload only images to generate a reel."
        }, status=400)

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

    return JsonResponse({
        "status": "success",
        "message": "Property has been added to the sequential compiler queue."
    })


def stop_reel(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)

    if property_obj.reel_status in ['QUEUED', 'PROCESSING']:
        if property_obj.reel_pid:
            try:
                os.kill(property_obj.reel_pid, signal.SIGTERM)
            except Exception as e:
                print(f"[SYSTEM WARNING] Process PID {property_obj.reel_pid} termination failed: {e}")

        property_obj.reel_status = 'NOT_GENERATED'
        property_obj.reel_pid = None
        property_obj.save(update_fields=['reel_status', 'reel_pid'])

        return JsonResponse({
            "status": "success",
            "message": "Reel compilation stopped successfully."
        })

    return JsonResponse({
        "status": "failed",
        "message": "No active rendering session was found for this property."
    }, status=400)


def check_reel_status(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)
    reel_url = None
    if property_obj.reel_video:
        try:
            reel_url = property_obj.reel_video.url
        except ValueError:
            pass

    return JsonResponse({
        "status": property_obj.reel_status,
        "reel_url": reel_url
    })


# ================= USER SIDE ROUTINES =================

def home(request):
    properties = Property.objects.prefetch_related('media').all().order_by('-id')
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
        next_url = quote(request.get_full_path(), safe='')
        return redirect(f'/?login_required=1&next={next_url}')

    property_obj = get_object_or_404(Property, pk=pk)
    is_favorite = FavoriteProperty.objects.filter(user=request.user, property=property_obj).exists()

    return render(request, 'property_detail.html', {
        'property': property_obj,
        'is_favorite': is_favorite,
    })


def profile_view(request):
    if not request.user.is_authenticated:
        return redirect('/?login_required=1&next=/profile/')

    customer = getattr(request.user, 'customer_profile', None)
    owner = getattr(request.user, 'owner_profile', None)

    phone = ''
    if customer and customer.phone:
        phone = customer.phone
    elif owner and owner.phone:
        phone = owner.phone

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

    ensure_owner_profile(request.user)
    properties = Property.objects.prefetch_related('media').filter(
        Q(posted_by=request.user) | Q(owners__user=request.user)
    ).distinct().order_by('-id')

    return render(request, 'owner_index.html', {
        'properties': properties,
    })


def owner_add_property(request):
    if not request.user.is_authenticated:
        return redirect('/?login_required=1&next=/owner/add/')

    ensure_owner_profile(request.user)
    return render(request, 'owner_add_property.html', {
        'edit_property': None,
        'tenant_combo': 'ALL',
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
        'building_choices': Property.BUILDING_TYPE_CHOICES,
        'furnishing_choices': Property.PROPERTY_TYPE_CHOICES,
        'parking_choices': Property.PARKING_CHOICES,
    })


@csrf_exempt
def owner_save_property(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized', 'error': 'Please sign in first.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method.'}, status=400)

    owner_profile = ensure_owner_profile(request.user)
    property_id = request.POST.get('property_id')

    poster_role = request.POST.get('poster_role', 'OWNER')
    if poster_role not in ('OWNER', 'AGENT'):
        poster_role = 'OWNER'

    building_type = request.POST.get('building_type', 'FLAT')
    if building_type not in dict(Property.BUILDING_TYPE_CHOICES):
        building_type = 'FLAT'

    targeted_tenant = request.POST.get('targeted_tenant', 'ALL')
    suit_family, suit_boys, suit_girls = map_targeted_tenant(targeted_tenant)

    has_parking = request.POST.get('has_parking') == 'YES'
    parking_type = request.POST.get('parking_type', 'BOTH') if has_parking else 'NONE'
    if parking_type not in dict(Property.PARKING_CHOICES):
        parking_type = 'BOTH' if has_parking else 'NONE'

    property_data = {
        "property_name": (request.POST.get('property_name') or '').strip(),
        "area": (request.POST.get('area') or '').strip(),
        "location": (request.POST.get('location') or '').strip(),
        "price": request.POST.get('price') or 0,
        "deposit": request.POST.get('deposit') or 0,
        "brokerage": (request.POST.get('brokerage') or '0').strip(),
        "type": request.POST.get('type', 'SEMI'),
        "building_type": building_type,
        "poster_role": poster_role,
        "description": (request.POST.get('description') or '').strip(),
        "suitable_for_family": suit_family,
        "suitable_for_bachelors_boys": suit_boys,
        "suitable_for_bachelors_girls": suit_girls,
        "has_lift": request.POST.get('has_lift') == 'on',
        "property_floor": (request.POST.get('property_floor') or '').strip(),
        "total_floors": (request.POST.get('total_floors') or '').strip(),
        "parking_type": parking_type,
        "sofa_count": safe_int(request.POST.get('sofa_count'), 0),
        "wardrobe_count": safe_int(request.POST.get('wardrobe_count'), 0),
        "geyser_count": safe_int(request.POST.get('geyser_count'), 0),
        "ac_count": safe_int(request.POST.get('ac_count'), 0),
        "bed_count": safe_int(request.POST.get('bed_count'), 0),
        "has_modular_kitchen": request.POST.get('has_modular_kitchen') == 'on',
        "has_fridge": request.POST.get('has_fridge') == 'on',
        "has_tv": request.POST.get('has_tv') == 'on',
        "has_washing_machine": request.POST.get('has_washing_machine') == 'on',
        "has_wifi": request.POST.get('has_wifi') == 'on',
    }

    if property_id:
        property_obj = get_object_or_404(
            Property,
            Q(posted_by=request.user) | Q(owners__user=request.user),
            id=property_id,
        )
        if 'files' in request.FILES and request.FILES.getlist('files'):
            property_obj.reel_video = None
        for key, value in property_data.items():
            setattr(property_obj, key, value)
        if not property_obj.posted_by:
            property_obj.posted_by = request.user
        property_obj.save()
    else:
        property_obj = Property.objects.create(posted_by=request.user, **property_data)

    owner_profile.properties.add(property_obj)

    files = request.FILES.getlist('files')
    poster_index = request.POST.get('poster_index')
    if poster_index is not None and len(files) > 0:
        PropertyMedia.objects.filter(property=property_obj, is_poster=True).update(is_poster=False)

    for index, file in enumerate(files):
        media_type = 'IMAGE' if (file.content_type or '').startswith('image') else 'VIDEO'
        PropertyMedia.objects.create(
            property=property_obj,
            file=file,
            media_type=media_type,
            is_poster=(str(index) == str(poster_index))
        )

    if property_obj.media.exists():
        if property_obj.reel_status == 'NO_MEDIA' or not property_obj.reel_video:
            property_obj.reel_status = 'NOT_GENERATED'
    else:
        property_obj.reel_status = 'NO_MEDIA'
        property_obj.reel_video = None
    property_obj.save(update_fields=['reel_video', 'reel_status'])

    return JsonResponse({"status": "success", "property_id": property_obj.id})


@csrf_exempt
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


@csrf_exempt
def owner_delete_media(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized'}, status=401)
    if request.method == 'POST':
        media = get_object_or_404(PropertyMedia, pk=pk)
        prop = media.property
        is_allowed = (prop.posted_by_id == request.user.id) or prop.owners.filter(user=request.user).exists()
        if not is_allowed:
            return JsonResponse({'status': 'forbidden'}, status=403)
        if media.file:
            media.file.delete(save=False)
        media.delete()
        prop.reel_video = None
        prop.reel_status = 'NOT_GENERATED' if prop.media.exists() else 'NO_MEDIA'
        prop.save(update_fields=['reel_video', 'reel_status'])
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'}, status=400)


# ================= AUTHENTICATION & FAVORITES APIs =================

@csrf_exempt
def api_login(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        identifier = (data.get('username') or '').strip()
        password = data.get('password') or ''

        # 1. Try direct username login
        user = authenticate(request, username=identifier, password=password)

        # 2. Fallback: Try matching 10-digit mobile number linked to Customer or Owner
        if user is None:
            cleaned_phone = clean_phone_number(identifier)
            if len(cleaned_phone) == 10:
                candidate_users = []
                for cust in Customer.objects.select_related('user').filter(phone=cleaned_phone, user__isnull=False):
                    candidate_users.append(cust.user)
                for own in Owner.objects.select_related('user').filter(phone=cleaned_phone, user__isnull=False):
                    candidate_users.append(own.user)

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


@csrf_exempt
def api_register(request):
    if request.method == 'POST':
        data = json.loads(request.body)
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
        if User.objects.filter(username__iexact=username).exists():
            return JsonResponse({'status': 'error', 'message': 'Username already exists.'}, status=400)
        if Customer.objects.filter(phone=phone, user__isnull=False).exists():
            return JsonResponse({'status': 'error', 'message': 'An account with this mobile number already exists.'}, status=400)

        user = User.objects.create_user(username=username, password=password, first_name=username)

        Customer.objects.create(
            user=user,
            phone=phone,
            name=username,
            bhk=bhk if bhk in dict(Customer.BHK_CHOICES) else '',
            area=area,
            tenant_type=tenant_type if tenant_type in dict(Customer.TENANT_TYPES) else '',
        )

        login(request, user)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error', 'message': 'Invalid request.'}, status=400)


def api_logout(request):
    logout(request)
    return redirect('home')


@csrf_exempt
def toggle_favorite(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized'}, status=401)

    if request.method == 'POST':
        data = json.loads(request.body)
        prop_id = data.get('property_id')
        property_obj = get_object_or_404(Property, id=prop_id)

        fav, created = FavoriteProperty.objects.get_or_create(user=request.user, property=property_obj)
        if not created:
            fav.delete()
            return JsonResponse({'status': 'removed'})
        return JsonResponse({'status': 'added'})
    return JsonResponse({'status': 'failed'}, status=400)


@csrf_exempt
def api_update_profile(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'unauthorized'}, status=401)

    if request.method == 'POST':
        data = json.loads(request.body)
        name = (data.get('name') or '').strip()
        phone = clean_phone_number(data.get('phone', ''))
        area = (data.get('area') or '').strip()
        bhk = (data.get('bhk') or '').strip()
        tenant_type = (data.get('tenant_type') or '').strip()

        if len(phone) != 10:
            return JsonResponse({'status': 'error', 'message': 'Please enter a valid 10-digit mobile number.'}, status=400)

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
                user=request.user,
                name=name or request.user.username,
                phone=phone,
                area=area,
                bhk=bhk if bhk in dict(Customer.BHK_CHOICES) else '',
                tenant_type=tenant_type if tenant_type in dict(Customer.TENANT_TYPES) else '',
            )

        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'}, status=400)


# ================= PRIVATE ADMIN LISTINGS DASHBOARD =================

def admin_dashboard(request):
    properties = Property.objects.prefetch_related('media').all().order_by('-id')
    return render(request, 'dashboard.html', {'properties': properties})


# ================= CUSTOMER & OWNER CRM DASHBOARDS =================

def customer_queryset_from_filters(request):
    customers = Customer.objects.all().order_by('-id')
    filters = {
        'phone': request.GET.get('phone', '').strip(),
        'name': request.GET.get('name', '').strip(),
        'area': request.GET.get('area', '').strip(),
        'tenant_type': request.GET.get('tenant_type', '').strip(),
        'bhk': request.GET.get('bhk', '').strip(),
        'person_count': request.GET.get('person_count', '').strip(),
        'furnishing_type': request.GET.get('furnishing_type', '').strip(),
        'customer_detail': request.GET.get('customer_detail', '').strip(),
        'last_contact_date': request.GET.get('last_contact_date', '').strip(),
        'q': request.GET.get('q', '').strip(),
    }
    if filters['q']:
        customers = customers.filter(
            Q(phone__icontains=filters['q']) |
            Q(name__icontains=filters['q']) |
            Q(area__icontains=filters['q']) |
            Q(customer_detail__icontains=filters['q'])
        )
    if filters['phone']:
        customers = customers.filter(phone__icontains=clean_phone_number(filters['phone']))
    if filters['name']:
        customers = customers.filter(name__icontains=filters['name'])
    if filters['area']:
        customers = customers.filter(area__icontains=filters['area'])
    if filters['tenant_type']:
        customers = customers.filter(tenant_type=filters['tenant_type'])
    if filters['bhk']:
        customers = customers.filter(bhk=filters['bhk'])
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
    return customers, filters


def owner_queryset_from_filters(request):
    owners = Owner.objects.prefetch_related('properties').all().order_by('-id')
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
            Q(phone__icontains=filters['q']) |
            Q(name__icontains=filters['q']) |
            Q(location_link__icontains=filters['q']) |
            Q(properties__property_name__icontains=filters['q'])
        ).distinct()
    if filters['phone']:
        owners = owners.filter(phone__icontains=clean_phone_number(filters['phone']))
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
    return owners, filters


def customer_dashboard(request):
    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        if action == 'delete_selected':
            Customer.objects.filter(id__in=request.POST.getlist('selected_ids')).delete()
            return redirect('customer_dashboard')
        if action == 'import_csv':
            csv_file = request.FILES.get('csv_file')
            if csv_file:
                rows = csv.DictReader(io.StringIO(csv_file.read().decode('utf-8-sig')))
                for row in rows:
                    phone = clean_phone_number(row.get('number') or row.get('phone'))
                    if not phone:
                        continue
                    Customer.objects.update_or_create(
                        phone=phone,
                        defaults={
                            'name': row.get('name', ''),
                            'area': row.get('area') or row.get('areas', ''),
                            'tenant_type': row.get('tenant_type', ''),
                            'bhk': (row.get('bhk') or '').upper().replace(' ', '') if (row.get('bhk') or '').lower() == '1room' else row.get('bhk', ''),
                            'person_count': safe_int(row.get('person_count')),
                            'furnishing_type': row.get('furnishing_type', ''),
                            'customer_detail': row.get('customer_detail') or row.get('customer', ''),
                            'last_contact_date': parse_date_value(row.get('last_contact_date')),
                        }
                    )
            return redirect('customer_dashboard')

        phone = clean_phone_number(request.POST.get('phone'))
        if phone:
            customer_id = request.POST.get('customer_id')
            data = {
                'phone': phone,
                'name': request.POST.get('name', ''),
                'area': request.POST.get('area', ''),
                'tenant_type': request.POST.get('tenant_type', ''),
                'bhk': request.POST.get('bhk', ''),
                'person_count': safe_int(request.POST.get('person_count')),
                'furnishing_type': request.POST.get('furnishing_type', ''),
                'customer_detail': request.POST.get('customer_detail', ''),
                'last_contact_date': parse_date_value(request.POST.get('last_contact_date')),
            }
            if customer_id:
                Customer.objects.filter(id=customer_id).update(**data)
            else:
                Customer.objects.create(**data)
        return redirect('customer_dashboard')

    customers, filters = customer_queryset_from_filters(request)
    edit_customer = Customer.objects.filter(id=request.GET.get('edit')).first() if request.GET.get('edit') else None
    per_page = get_per_page(request)
    paginator = Paginator(customers, per_page)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'customers.html', {
        'page_obj': page_obj,
        'filters': filters,
        'per_page': per_page,
        'edit_customer': edit_customer,
        'tenant_types': Customer.TENANT_TYPES,
        'bhk_choices': Customer.BHK_CHOICES,
        'furnishing_choices': Customer.FURNISHING,
    })


def owner_dashboard(request):
    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        if action == 'delete_selected':
            Owner.objects.filter(id__in=request.POST.getlist('selected_ids')).delete()
            return redirect('owner_dashboard')
        if action == 'import_csv':
            csv_file = request.FILES.get('csv_file')
            if csv_file:
                rows = csv.DictReader(io.StringIO(csv_file.read().decode('utf-8-sig')))
                for row in rows:
                    phone = clean_phone_number(row.get('number') or row.get('phone'))
                    if not phone:
                        continue
                    owner, _ = Owner.objects.update_or_create(
                        phone=phone,
                        defaults={
                            'name': row.get('name', ''),
                            'location_link': row.get('location_link', ''),
                            'bhk_type': row.get('bhk_type', ''),
                            'last_contacted': parse_date_value(row.get('last_contacted')),
                        }
                    )
                    property_names = [p.strip() for p in (row.get('properties') or '').split('|') if p.strip()]
                    if property_names:
                        owner.properties.set(Property.objects.filter(property_name__in=property_names))
            return redirect('owner_dashboard')

        phone = clean_phone_number(request.POST.get('phone'))
        if phone:
            owner_id = request.POST.get('owner_id')
            data = {
                'phone': phone,
                'name': request.POST.get('name', ''),
                'location_link': request.POST.get('location_link', ''),
                'bhk_type': request.POST.get('bhk_type', ''),
                'last_contacted': parse_date_value(request.POST.get('last_contacted')),
            }
            if owner_id:
                owner = get_object_or_404(Owner, id=owner_id)
                for key, value in data.items():
                    setattr(owner, key, value)
                owner.save()
            else:
                owner = Owner.objects.create(**data)
            owner.properties.set(request.POST.getlist('properties'))
        return redirect('owner_dashboard')

    owners, filters = owner_queryset_from_filters(request)
    edit_owner = Owner.objects.filter(id=request.GET.get('edit')).first() if request.GET.get('edit') else None
    selected_property_ids = list(edit_owner.properties.values_list('id', flat=True)) if edit_owner else []
    per_page = get_per_page(request)
    paginator = Paginator(owners, per_page)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'owners.html', {
        'page_obj': page_obj,
        'filters': filters,
        'per_page': per_page,
        'edit_owner': edit_owner,
        'properties': Property.objects.all().order_by('property_name'),
        'selected_property_ids': selected_property_ids,
        'bhk_choices': Owner.BHK_CHOICES,
    })


def delete_customer(request, pk):
    if request.method == 'POST':
        get_object_or_404(Customer, pk=pk).delete()
    return redirect('customer_dashboard')


def delete_owner(request, pk):
    if request.method == 'POST':
        get_object_or_404(Owner, pk=pk).delete()
    return redirect('owner_dashboard')


def customer_demo_csv(request):
    rows = [
        ['number', 'name', 'area', 'tenant_type', 'bhk', 'person_count', 'furnishing_type', 'customer_detail', 'last_contact_date'],
        ['9876543210', 'Amit Shah', 'Andheri West', 'FAMILY', '2', '4', 'SEMI', 'Needs parking and lift near metro.', '2026-06-20'],
        ['9123456780', 'Priya Nair', 'Powai', 'BACHELOR_GIRLS', '1', '2', 'FULL', 'Prefers furnished flat with wifi.', '2026-06-22'],
        ['9988776655', 'Rahul Mehta', 'Bandra', 'BACHELOR_BOYS', '1ROOM', '1', 'UNFURNISHED', 'Looking for budget room close to office.', '2026-06-25'],
    ]
    return csv_response('customer_demo.csv', rows)


def owner_demo_csv(request):
    rows = [
        ['number', 'name', 'location_link', 'bhk_type', 'last_contacted', 'properties'],
        ['9876501234', 'Sunita Kapoor', 'https://maps.google.com/?q=Andheri+West', '2', '2026-06-21', ''],
        ['9123409876', 'Vikram Jain', 'https://maps.google.com/?q=Powai', '1', '2026-06-24', ''],
        ['9988701122', 'Neha Rao', 'https://maps.google.com/?q=Bandra', '3', '2026-06-26', ''],
    ]
    return csv_response('owner_demo.csv', rows)


def export_customers_csv(request):
    customers, _ = customer_queryset_from_filters(request)
    rows = [['number', 'name', 'area', 'tenant_type', 'bhk', 'person_count', 'furnishing_type', 'customer_detail', 'last_contact_date']]
    for customer in customers:
        rows.append([
            customer.phone, customer.name, customer.area, customer.tenant_type, customer.bhk,
            customer.person_count, customer.furnishing_type, customer.customer_detail,
            customer.last_contact_date or ''
        ])
    return csv_response('customers_export.csv', rows)


def export_owners_csv(request):
    owners, _ = owner_queryset_from_filters(request)
    rows = [['number', 'name', 'location_link', 'bhk_type', 'last_contacted', 'properties']]
    for owner in owners:
        rows.append([
            owner.phone, owner.name, owner.location_link, owner.bhk_type, owner.last_contacted or '',
            '|'.join(owner.properties.values_list('property_name', flat=True))
        ])
    return csv_response('owners_export.csv', rows)


def csv_response(filename, rows):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerows(rows)
    return response


# ================= ADMIN PROPERTY CRUD =================

@csrf_exempt
def save_property(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method.'}, status=400)

    property_id = request.POST.get('property_id')
    property_data = {
        "property_name": request.POST.get('property_name'),
        "area": request.POST.get('area'),
        "location": request.POST.get('location'),
        "price": request.POST.get('price'),
        "deposit": request.POST.get('deposit'),
        "brokerage": request.POST.get('brokerage'),
        "type": request.POST.get('type'),
        "building_type": request.POST.get('building_type', 'FLAT'),
        "description": request.POST.get('description'),
        "suitable_for_family": request.POST.get('suitable_for_family') == 'on',
        "suitable_for_bachelors_boys": request.POST.get('suitable_for_bachelors_boys') == 'on',
        "suitable_for_bachelors_girls": request.POST.get('suitable_for_bachelors_girls') == 'on',
        "has_lift": request.POST.get('has_lift') == 'on',
        "property_floor": request.POST.get('property_floor', ''),
        "total_floors": request.POST.get('total_floors', ''),
        "parking_type": request.POST.get('parking_type', 'NONE'),
        "sofa_count": int(request.POST.get('sofa_count', 0) or 0),
        "wardrobe_count": int(request.POST.get('wardrobe_count', 0) or 0),
        "geyser_count": int(request.POST.get('geyser_count', 0) or 0),
        "ac_count": int(request.POST.get('ac_count', 0) or 0),
        "bed_count": int(request.POST.get('bed_count', 0) or 0),
        "has_modular_kitchen": request.POST.get('has_modular_kitchen') == 'on',
        "has_fridge": request.POST.get('has_fridge') == 'on',
        "has_tv": request.POST.get('has_tv') == 'on',
        "has_washing_machine": request.POST.get('has_washing_machine') == 'on',
        "has_wifi": request.POST.get('has_wifi') == 'on',
    }

    if property_id:
        property_obj = get_object_or_404(Property, id=property_id)
        if 'files' in request.FILES and request.FILES.getlist('files'):
            property_obj.reel_video = None
        for key, value in property_data.items():
            setattr(property_obj, key, value)
        property_obj.save()
    else:
        property_obj = Property.objects.create(**property_data)

    files = request.FILES.getlist('files')
    poster_index = request.POST.get('poster_index')
    if poster_index is not None and len(files) > 0:
        PropertyMedia.objects.filter(property=property_obj, is_poster=True).update(is_poster=False)

    for index, file in enumerate(files):
        media_type = 'IMAGE' if file.content_type.startswith('image') else 'VIDEO'
        PropertyMedia.objects.create(
            property=property_obj,
            file=file,
            media_type=media_type,
            is_poster=(str(index) == str(poster_index))
        )

    if property_obj.media.exists():
        if property_obj.reel_status == 'NO_MEDIA' or not property_obj.reel_video:
            property_obj.reel_status = 'NOT_GENERATED'
    else:
        property_obj.reel_status = 'NO_MEDIA'
        property_obj.reel_video = None

    property_obj.save(update_fields=['reel_video', 'reel_status'])

    return JsonResponse({
        "status": "success",
        "property_id": property_obj.id
    })


def delete_property(request, pk):
    if request.method == 'POST':
        property_obj = get_object_or_404(Property, pk=pk)
        if property_obj.reel_video:
            property_obj.reel_video.delete(save=False)
        property_obj.delete()
    return redirect('admin_dashboard')


def get_property(request, pk):
    try:
        property_obj = Property.objects.prefetch_related('media').get(pk=pk)
        media_data = [
            {
                "id": m.id,
                "url": m.file.url,
                "type": m.media_type,
                "is_poster": m.is_poster
            }
            for m in property_obj.media.all()
        ]
        return JsonResponse({
            "id": property_obj.id,
            "property_name": property_obj.property_name,
            "area": property_obj.area,
            "location": property_obj.location,
            "price": str(property_obj.price),
            "deposit": str(property_obj.deposit),
            "brokerage": property_obj.brokerage,
            "type": property_obj.type,
            "building_type": property_obj.building_type,
            "description": property_obj.description,
            "suitable_for_family": property_obj.suitable_for_family,
            "suitable_for_bachelors_boys": property_obj.suitable_for_bachelors_boys,
            "suitable_for_bachelors_girls": property_obj.suitable_for_bachelors_girls,
            "has_lift": property_obj.has_lift,
            "property_floor": property_obj.property_floor,
            "total_floors": property_obj.total_floors,
            "parking_type": property_obj.parking_type,
            "sofa_count": property_obj.sofa_count,
            "wardrobe_count": property_obj.wardrobe_count,
            "geyser_count": property_obj.geyser_count,
            "ac_count": property_obj.ac_count,
            "bed_count": property_obj.bed_count,
            "has_modular_kitchen": property_obj.has_modular_kitchen,
            "has_fridge": property_obj.has_fridge,
            "has_tv": property_obj.has_tv,
            "has_washing_machine": property_obj.has_washing_machine,
            "has_wifi": property_obj.has_wifi,
            "media": media_data
        })
    except Property.DoesNotExist:
        return JsonResponse({"error": "Listing details not found"}, status=404)


@csrf_exempt
def delete_media(request, pk):
    if request.method == 'POST':
        media = get_object_or_404(PropertyMedia, pk=pk)
        property_obj = media.property
        if media.file:
            media.file.delete(save=False)
        media.delete()

        property_obj.reel_video = None
        if property_obj.media.exists():
            property_obj.reel_status = 'NOT_GENERATED'
        else:
            property_obj.reel_status = 'NO_MEDIA'
        property_obj.save(update_fields=['reel_video', 'reel_status'])
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'}, status=400)
```

---

### 4. `admin.py` & `serializers.py`
*(Kept clean and compatible)*
```python
# admin.py
from django.contrib import admin
from .models import Customer, Owner, Property, PropertyMedia, FavoriteProperty

admin.site.register(Property)
admin.site.register(PropertyMedia)
admin.site.register(Customer)
admin.site.register(Owner)
admin.site.register(FavoriteProperty)
```

```python
# serializers.py
from rest_framework import serializers
from .models import Property, PropertyMedia


class PropertyMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyMedia
        fields = ['id', 'file', 'media_type']


class PropertySerializer(serializers.ModelSerializer):
    media = PropertyMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Property
        fields = '__all__'
```

---

### 5. `templates/index.html`
```html
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <title>VH Rentals | Premium Living</title>

    <style>
        html { opacity: 0; transition: opacity 0.2s ease-in-out; }
        html.tw-loaded { opacity: 1; }
    </style>
    <script>
        if (localStorage.theme === 'dark') document.documentElement.classList.add('dark');
        window.tailwind = {
            config: {
                darkMode: 'class',
                theme: { extend: { colors: { primary: '#2563eb', secondary: '#64748b', accent: '#f59e0b', whatsapp: '#25D366' } } }
            }
        };
    </script>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        (function() {
            var revealed = false;
            function reveal() {
                if (!revealed) {
                    revealed = true;
                    document.documentElement.classList.add('tw-loaded');
                }
            }
            function hasTailwindStyles() {
                var styles = document.head.querySelectorAll('style');
                for (var i = 0; i < styles.length; i++) {
                    if (styles[i].textContent && styles[i].textContent.indexOf('--tw-') !== -1) return true;
                }
                return false;
            }
            var observer = new MutationObserver(function() {
                if (hasTailwindStyles()) {
                    observer.disconnect();
                    requestAnimationFrame(reveal);
                }
            });
            observer.observe(document.head, { childList: true, subtree: true });
            window.addEventListener('load', function() { setTimeout(reveal, 50); });
            setTimeout(reveal, 450);
        })();
    </script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">

    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        body { font-family: 'Plus Jakarta Sans', sans-serif; -webkit-tap-highlight-color: transparent; }
        .hide-scrollbar::-webkit-scrollbar { display: none; }
        .hide-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }

        .property-card { transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1); }
        @media (min-width: 768px) {
            .property-card:hover { transform: translateY(-6px); box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04); }
        }
        .card-image-overlay { background: linear-gradient(180deg, rgba(0,0,0,0.4) 0%, rgba(0,0,0,0) 40%, rgba(0,0,0,0.65) 100%); }
        .media-preview { width: 100%; height: 100%; object-fit: cover; }
        .nav-item-active { color: #2563eb; font-weight: 700; }
        .dark .nav-item-active { color: #60a5fa; }
        .filter-pill-active { background-color: #2563eb; color: #ffffff; border-color: #2563eb; }
    </style>
</head>
<body class="bg-[#f8fafc] dark:bg-slate-950 text-slate-900 dark:text-slate-100 antialiased pb-24 md:pb-10">

    <!-- Auth Modal (Login / Register Popup) -->
    <div id="auth-modal" class="fixed inset-0 z-[200] bg-black/60 backdrop-blur-sm hidden items-center justify-center p-4 transition-opacity">
        <div class="bg-white dark:bg-slate-900 w-full max-w-md rounded-[2rem] p-6 md:p-8 shadow-2xl relative border border-slate-100 dark:border-slate-800 max-h-[92vh] overflow-y-auto hide-scrollbar">
            <button onclick="closeAuthModal()" class="absolute top-5 right-5 w-8 h-8 flex items-center justify-center rounded-full bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-slate-500 transition-colors" title="Close">
                <i class="fa-solid fa-times"></i>
            </button>

            <div class="text-center mb-5">
                <div class="w-12 h-12 mx-auto mb-3 bg-gradient-to-br from-blue-600 to-blue-800 rounded-2xl flex items-center justify-center text-white font-black shadow-lg shadow-blue-500/20 text-lg">VH</div>
                <h2 id="auth-title" class="text-2xl font-extrabold">Welcome Back</h2>
                <p id="auth-subtitle" class="text-xs font-medium text-slate-500 dark:text-slate-400 mt-1">Sign in with your username or mobile number</p>
            </div>

            <div id="auth-context-banner" class="hidden mb-4 px-4 py-2.5 rounded-xl bg-blue-50 dark:bg-blue-900/30 border border-blue-100 dark:border-blue-800 text-blue-700 dark:text-blue-300 text-xs font-bold text-center">
                <i class="fa-solid fa-lock mr-1.5"></i> Sign in to view full property details
            </div>

            <form id="auth-form" onsubmit="handleAuth(event)" class="space-y-4">
                <input type="hidden" id="auth-action" value="login">

                <!-- Login View Fields -->
                <div id="login-fields" class="space-y-4">
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Username or Mobile</label>
                        <div class="relative mt-1">
                            <i class="fa-solid fa-user absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400 text-xs"></i>
                            <input type="text" id="login-identifier" placeholder="Username or 10-digit mobile" class="w-full pl-10 pr-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 text-sm transition-all">
                        </div>
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Password</label>
                        <div class="relative mt-1">
                            <i class="fa-solid fa-key absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400 text-xs"></i>
                            <input type="password" id="login-pass" placeholder="Enter your password" class="w-full pl-10 pr-10 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 text-sm transition-all">
                            <button type="button" onclick="togglePasswordVisibility('login-pass', this)" class="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 text-xs">
                                <i class="fa-regular fa-eye"></i>
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Register View Fields -->
                <div id="register-fields" class="hidden space-y-3.5">
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Username <span class="text-rose-500">*</span></label>
                        <input type="text" id="reg-user" placeholder="Choose a username" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm transition-all">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Mobile Number <span class="text-rose-500">*</span></label>
                        <input type="tel" id="reg-phone" maxlength="13" placeholder="10-digit mobile number" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm transition-all">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Password <span class="text-rose-500">*</span></label>
                        <div class="relative mt-1">
                            <input type="password" id="reg-pass" placeholder="Create password" class="w-full pl-4 pr-10 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm transition-all">
                            <button type="button" onclick="togglePasswordVisibility('reg-pass', this)" class="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 text-xs">
                                <i class="fa-regular fa-eye"></i>
                            </button>
                        </div>
                    </div>

                    <!-- Optional Preferences -->
                    <div class="pt-2 border-t border-slate-100 dark:border-slate-800 space-y-3">
                        <p class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Your Preferences (Optional)</p>
                        <div class="grid grid-cols-2 gap-3">
                            <div>
                                <label class="text-[11px] font-bold text-slate-500">BHK</label>
                                <div class="relative mt-1">
                                    <select id="reg-bhk" class="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-xs font-semibold">
                                        <option value="">Any BHK</option>
                                        <option value="1ROOM">1 Room</option>
                                        <option value="1">1 BHK</option>
                                        <option value="2">2 BHK</option>
                                        <option value="3">3 BHK</option>
                                    </select>
                                </div>
                            </div>
                            <div>
                                <label class="text-[11px] font-bold text-slate-500">Tenant Type</label>
                                <div class="relative mt-1">
                                    <select id="reg-tenant" class="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-xs font-semibold">
                                        <option value="">Any</option>
                                        <option value="FAMILY">Family</option>
                                        <option value="BACHELOR_BOYS">Bachelor Boys</option>
                                        <option value="BACHELOR_GIRLS">Bachelor Girls</option>
                                    </select>
                                </div>
                            </div>
                        </div>
                        <div>
                            <label class="text-[11px] font-bold text-slate-500">Preferred Area</label>
                            <input type="text" id="reg-area" placeholder="e.g. Satellite, Prahlad Nagar" class="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-xs font-semibold">
                        </div>
                    </div>
                </div>

                <p id="auth-error" class="text-xs font-bold text-rose-500 hidden bg-rose-50 dark:bg-rose-900/20 px-3 py-2 rounded-xl"></p>

                <button type="submit" id="auth-submit-btn" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 rounded-xl shadow-lg shadow-blue-500/30 transition-transform active:scale-95">
                    Sign In
                </button>
            </form>

            <!-- Bottom Switch Text -->
            <div class="mt-5 text-center space-y-2">
                <p id="switch-to-register-text" class="text-xs font-medium text-slate-500 dark:text-slate-400">
                    Not registered yet?
                    <button type="button" onclick="switchAuthTab('register')" class="text-blue-600 dark:text-blue-400 font-extrabold hover:underline ml-1">Register</button>
                </p>
                <p id="switch-to-login-text" class="hidden text-xs font-medium text-slate-500 dark:text-slate-400">
                    Already have an account?
                    <button type="button" onclick="switchAuthTab('login')" class="text-blue-600 dark:text-blue-400 font-extrabold hover:underline ml-1">Sign In</button>
                </p>
                <button type="button" onclick="closeAuthModal()" class="text-[11px] font-bold text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 underline pt-1">
                    Continue without signing in
                </button>
            </div>
        </div>
    </div>

    <!-- In-Section Filter Bottom Sheet / Modal (Zero overflowing native selects) -->
    <div id="filter-modal" class="fixed inset-0 z-[200] hidden flex-col justify-end md:justify-center md:items-center transition-opacity">
        <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" onclick="toggleFilterModal(false)"></div>
        <div id="filter-sheet" class="relative bg-white dark:bg-slate-900 w-full md:w-[460px] rounded-t-[2rem] md:rounded-[2rem] p-6 transition-transform translate-y-full duration-300 flex flex-col max-h-[86vh] overflow-hidden">
            <div class="flex justify-between items-center mb-5 shrink-0">
                <h3 class="font-extrabold text-xl">Search Filters</h3>
                <button onclick="toggleFilterModal(false)" class="w-8 h-8 bg-slate-100 dark:bg-slate-800 rounded-full flex items-center justify-center text-slate-500 hover:text-slate-800"><i class="fa-solid fa-times"></i></button>
            </div>

            <div class="space-y-5 overflow-y-auto hide-scrollbar flex-1 pb-4 pr-0.5">
                <!-- Sort By (In-section pills) -->
                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">Sort By</label>
                    <input type="hidden" id="f-sort" value="newest">
                    <div class="grid grid-cols-3 gap-2">
                        <button type="button" onclick="setFilterChip('sort', 'newest', this)" data-group="sort" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active transition-all">Newest</button>
                        <button type="button" onclick="setFilterChip('sort', 'price_low', this)" data-group="sort" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Low → High</button>
                        <button type="button" onclick="setFilterChip('sort', 'price_high', this)" data-group="sort" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">High → Low</button>
                    </div>
                </div>

                <!-- Locality (In-section expandable dropdown — stays strictly inside section) -->
                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2 block">Locality / Area</label>
                    <input type="hidden" id="f-area" value="">
                    <button type="button" onclick="toggleLocalityDropdown()" class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 flex items-center justify-between text-xs font-bold text-slate-700 dark:text-slate-200">
                        <span id="f-area-label" class="truncate">All Areas</span>
                        <i id="f-area-chevron" class="fa-solid fa-chevron-down text-[10px] text-slate-400 transition-transform"></i>
                    </button>
                    <div id="f-area-panel" class="hidden mt-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 overflow-hidden">
                        <div class="p-2 border-b border-slate-100 dark:border-slate-800">
                            <input type="text" id="f-area-search" oninput="filterLocalityOptions(this.value)" placeholder="Filter locality..." class="w-full px-3 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800 text-xs outline-none">
                        </div>
                        <div id="f-area-options" class="max-h-40 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800 text-xs">
                            <!-- Populated by JS -->
                        </div>
                    </div>
                </div>

                <!-- Property Building Type (In-section pills) -->
                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">Property Type</label>
                    <input type="hidden" id="f-building" value="">
                    <div class="flex flex-wrap gap-2">
                        <button type="button" onclick="setFilterChip('building', '', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active transition-all">Any</button>
                        <button type="button" onclick="setFilterChip('building', 'FLAT', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Flat</button>
                        <button type="button" onclick="setFilterChip('building', 'HOUSE', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">House</button>
                        <button type="button" onclick="setFilterChip('building', 'BUNGLOW', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Bungalow</button>
                        <button type="button" onclick="setFilterChip('building', 'TENNAMENT', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Tenement</button>
                    </div>
                </div>

                <!-- BHK (In-section pills) -->
                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">BHK</label>
                    <input type="hidden" id="f-bhk" value="">
                    <div class="flex flex-wrap gap-2">
                        <button type="button" onclick="setFilterChip('bhk', '', this)" data-group="bhk" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active transition-all">Any</button>
                        <button type="button" onclick="setFilterChip('bhk', '1', this)" data-group="bhk" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">1 BHK</button>
                        <button type="button" onclick="setFilterChip('bhk', '2', this)" data-group="bhk" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">2 BHK</button>
                        <button type="button" onclick="setFilterChip('bhk', '3', this)" data-group="bhk" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">3 BHK</button>
                        <button type="button" onclick="setFilterChip('bhk', '4', this)" data-group="bhk" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">4+ BHK</button>
                    </div>
                </div>

                <!-- Furnishing (In-section pills) -->
                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">Furnishing</label>
                    <input type="hidden" id="f-furnish" value="">
                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
                        <button type="button" onclick="setFilterChip('furnish', '', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active transition-all">Any</button>
                        <button type="button" onclick="setFilterChip('furnish', 'FULL', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Full</button>
                        <button type="button" onclick="setFilterChip('furnish', 'SEMI', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Semi</button>
                        <button type="button" onclick="setFilterChip('furnish', 'UNFURNISHED', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Unfurnished</button>
                    </div>
                </div>

                <!-- Tenant Preference (In-section pills) -->
                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">Tenant Preference</label>
                    <input type="hidden" id="f-tenant" value="">
                    <div class="grid grid-cols-2 gap-2">
                        <button type="button" onclick="setFilterChip('tenant', '', this)" data-group="tenant" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active transition-all">Any Tenant</button>
                        <button type="button" onclick="setFilterChip('tenant', 'family', this)" data-group="tenant" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Family</button>
                        <button type="button" onclick="setFilterChip('tenant', 'bachelor_boy', this)" data-group="tenant" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Bachelor Boys</button>
                        <button type="button" onclick="setFilterChip('tenant', 'bachelor_girl', this)" data-group="tenant" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 transition-all">Bachelor Girls</button>
                    </div>
                </div>
            </div>

            <div class="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800 flex gap-3 shrink-0">
                <button onclick="resetFilters(); toggleFilterModal(false)" class="flex-1 py-3.5 rounded-xl bg-slate-100 dark:bg-slate-800 font-bold text-slate-600 dark:text-slate-300">Clear</button>
                <button onclick="applyFiltersAndCloseModal()" class="flex-[2] py-3.5 rounded-xl bg-blue-600 text-white font-bold shadow-lg shadow-blue-500/30">Show Results</button>
            </div>
        </div>
    </div>

    <!-- Top Navigation & Unified Search Bar -->
    <header class="sticky top-0 z-50 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl border-b border-slate-200/50 dark:border-slate-800">
        <div class="max-w-7xl mx-auto px-4 h-16 flex justify-between items-center">
            <!-- Brand -->
            <div class="flex items-center gap-2.5 cursor-pointer" onclick="window.location.href='/'">
                <div class="w-9 h-9 bg-gradient-to-br from-blue-600 to-blue-800 rounded-xl flex items-center justify-center text-white font-black shadow-lg shadow-blue-500/20 text-lg tracking-tighter">VH</div>
                <span class="font-extrabold text-xl tracking-tight text-slate-800 dark:text-white">Rentals</span>
            </div>

            <!-- Desktop Links (NO Add Property option on user screen) -->
            <div class="hidden md:flex items-center gap-5">
                <button onclick="resetFilters()" class="text-sm font-semibold text-slate-600 dark:text-slate-300 hover:text-blue-600 transition-colors">Explore</button>
                <button onclick="showFavoritesOnly()" class="text-sm font-semibold text-slate-600 dark:text-slate-300 hover:text-rose-500 transition-colors">Saved</button>

                <div class="h-5 w-[1px] bg-slate-200 dark:bg-slate-700 mx-1"></div>
                <button onclick="toggleTheme()" class="text-slate-400 hover:text-blue-600 transition-colors"><i class="fa-solid fa-moon text-lg"></i></button>

                {% if request.user.is_authenticated %}
                    <a href="{% url 'profile' %}" class="bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-white px-5 py-2 rounded-full text-sm font-bold hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors flex items-center gap-2">
                        <i class="fa-solid fa-user-circle"></i> Profile
                    </a>
                {% else %}
                    <button onclick="openAuthModal(false)" class="bg-blue-600 text-white px-6 py-2 rounded-full text-sm font-bold hover:bg-blue-700 shadow-md transition-transform active:scale-95">Sign In</button>
                {% endif %}
            </div>

            <!-- Mobile Dark Mode Icon -->
            <div class="flex md:hidden items-center gap-3">
                <button onclick="toggleTheme()" class="w-9 h-9 flex items-center justify-center bg-slate-100 dark:bg-slate-800 rounded-full text-slate-600 dark:text-slate-300">
                    <i class="fa-solid fa-moon"></i>
                </button>
            </div>
        </div>

        <!-- Universal Search & Filter Bar -->
        <div class="bg-white/90 dark:bg-slate-900/90 border-t border-slate-200/50 dark:border-slate-800 px-4 py-3 shadow-sm relative z-40">
            <div class="max-w-3xl mx-auto flex gap-2">
                <div class="relative flex-1">
                    <i class="fa-solid fa-search absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-sm"></i>
                    <input type="text" id="main-search" oninput="applyFilters()" placeholder="Search location or title..." class="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-sm font-medium outline-none focus:ring-2 focus:ring-blue-500 transition-all">
                </div>
                <button onclick="toggleFilterModal(true)" class="w-11 h-11 shrink-0 flex items-center justify-center bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 rounded-xl transition-transform active:scale-95">
                    <i class="fa-solid fa-sliders"></i>
                </button>
            </div>
        </div>
    </header>

    <!-- Main Content -->
    <main class="pt-6 px-4 max-w-7xl mx-auto">
        <div class="flex justify-between items-end mb-6">
            <h1 id="listing-count" class="text-lg md:text-xl font-extrabold text-slate-800 dark:text-white">Discover Properties</h1>
            <button onclick="resetFilters()" class="text-xs font-bold text-slate-400 hover:text-blue-600 uppercase tracking-wider hidden md:block">Clear Filters</button>
        </div>

        <div id="grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 transition-all duration-300">
            <!-- Injected via JS -->
        </div>
    </main>

    <!-- Mobile Bottom Navigation Bar (NO Add Property option on user screen) -->
    <div class="md:hidden fixed bottom-0 left-0 right-0 bg-white/95 dark:bg-slate-900/95 backdrop-blur-xl border-t border-slate-200 dark:border-slate-800 z-50 px-6 py-2 shadow-[0_-10px_40px_rgba(0,0,0,0.05)]">
        <div class="flex justify-around items-center text-[10px] font-bold text-slate-400">
            <button onclick="resetFilters()" id="nav-home" class="flex flex-col items-center gap-1 p-2 nav-item-active transition-colors">
                <i class="fa-solid fa-house text-lg mb-0.5"></i><span>Explore</span>
            </button>
            <button onclick="showFavoritesOnly()" id="nav-fav" class="flex flex-col items-center gap-1 p-2 hover:text-rose-500 transition-colors">
                <i class="fa-solid fa-heart text-lg mb-0.5"></i><span>Saved</span>
            </button>

            {% if request.user.is_authenticated %}
                <a href="{% url 'profile' %}" class="flex flex-col items-center gap-1 p-2 hover:text-blue-600 transition-colors">
                    <div class="w-6 h-6 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center text-slate-700 dark:text-slate-300 mb-0.5">
                        <i class="fa-solid fa-user text-xs"></i>
                    </div>
                    <span>Profile</span>
                </a>
            {% else %}
                <a href="tel:9825154001" class="flex flex-col items-center gap-1 p-2 hover:text-emerald-500 transition-colors">
                    <i class="fa-brands fa-whatsapp text-lg mb-0.5"></i><span>Contact</span>
                </a>
                <button onclick="openAuthModal(false)" class="flex flex-col items-center gap-1 p-2 hover:text-blue-600 transition-colors">
                    <i class="fa-regular fa-circle-user text-lg mb-0.5"></i><span>Login</span>
                </button>
            {% endif %}
        </div>
    </div>

    <script>
        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
        let userFavorites = {{ user_favorites|safe|default:"[]" }};
        const isAuthenticated = {{ request.user.is_authenticated|yesno:"true,false" }};
        let showingFavoritesOnly = false;
        let pendingRedirectUrl = null;
        let uniqueAreas = [];

        const allProperties = [
            {% for property in properties %}
            {
                id: {{ property.id }},
                title: "{{ property.property_name|escapejs }}",
                location: "{{ property.location|escapejs }}",
                area: "{{ property.area|escapejs }}",
                price: {{ property.price|floatformat:0 }},
                bhk: parseInt("{{ property.property_name|escapejs }}".match(/\d+/)) || 2,
                furnishing: "{{ property.type }}",
                buildingType: "{{ property.building_type }}",
                buildingTypeLabel: "{{ property.get_building_type_display|escapejs }}",
                dateAdded: "{{ property.created_at|date:'M d' }}",
                timestamp: new Date("{{ property.created_at|date:'c' }}").getTime(),
                tenantInfo: {
                    isFamily: {{ property.suitable_for_family|yesno:"true,false" }},
                    isBoy: {{ property.suitable_for_bachelors_boys|yesno:"true,false" }},
                    isGirl: {{ property.suitable_for_bachelors_girls|yesno:"true,false" }}
                },
                media: [ {% for m in property.media.all %} { url: "{{ m.file.url }}", type: "{{ m.media_type }}" }, {% endfor %} ]
            },
            {% endfor %}
        ];

        // --- AUTHENTICATION LOGIC ---
        function openAuthModal(requireNotice, redirectUrl = null) {
            if (redirectUrl) pendingRedirectUrl = redirectUrl;
            const modal = document.getElementById('auth-modal');
            const banner = document.getElementById('auth-context-banner');
            if (requireNotice) banner.classList.remove('hidden');
            else banner.classList.add('hidden');
            document.getElementById('auth-error').classList.add('hidden');
            modal.classList.remove('hidden');
            modal.classList.add('flex');
        }

        function closeAuthModal() {
            pendingRedirectUrl = null;
            const modal = document.getElementById('auth-modal');
            modal.classList.add('hidden');
            modal.classList.remove('flex');
        }

        function togglePasswordVisibility(inputId, btn) {
            const inp = document.getElementById(inputId);
            const icon = btn.querySelector('i');
            if (inp.type === 'password') {
                inp.type = 'text';
                icon.className = 'fa-regular fa-eye-slash';
            } else {
                inp.type = 'password';
                icon.className = 'fa-regular fa-eye';
            }
        }

        function switchAuthTab(type) {
            document.getElementById('auth-action').value = type;
            document.getElementById('auth-error').classList.add('hidden');
            const isLogin = type === 'login';

            document.getElementById('auth-title').innerText = isLogin ? "Welcome Back" : "Create Account";
            document.getElementById('auth-subtitle').innerText = isLogin
                ? "Sign in with your username or mobile number"
                : "Register to explore properties & save favorites";

            document.getElementById('login-fields').classList.toggle('hidden', !isLogin);
            document.getElementById('register-fields').classList.toggle('hidden', isLogin);

            document.getElementById('switch-to-register-text').classList.toggle('hidden', !isLogin);
            document.getElementById('switch-to-login-text').classList.toggle('hidden', isLogin);
            document.getElementById('auth-submit-btn').innerText = isLogin ? "Sign In" : "Create Account";
        }

        async function handleAuth(e) {
            e.preventDefault();
            const action = document.getElementById('auth-action').value;
            const errEl = document.getElementById('auth-error');
            const submitBtn = document.getElementById('auth-submit-btn');
            errEl.classList.add('hidden');

            let payload = {};
            if (action === 'login') {
                const identifier = document.getElementById('login-identifier').value.trim();
                const password = document.getElementById('login-pass').value;
                if (!identifier || !password) {
                    errEl.innerText = "Please enter your username/mobile and password.";
                    errEl.classList.remove('hidden');
                    return;
                }
                payload = { username: identifier, password: password };
            } else {
                const username = document.getElementById('reg-user').value.trim();
                const phone = document.getElementById('reg-phone').value.trim();
                const password = document.getElementById('reg-pass').value;
                if (!username || !phone || !password) {
                    errEl.innerText = "Username, mobile number, and password are required.";
                    errEl.classList.remove('hidden');
                    return;
                }
                payload = {
                    username: username,
                    phone: phone,
                    password: password,
                    bhk: document.getElementById('reg-bhk').value,
                    area: document.getElementById('reg-area').value.trim(),
                    tenant_type: document.getElementById('reg-tenant').value
                };
            }

            const url = action === 'login' ? '/api/auth/login/' : '/api/auth/register/';
            submitBtn.disabled = true;
            submitBtn.innerText = "Please wait...";

            try {
                const res = await fetch(url, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.status === 'success') {
                    if (pendingRedirectUrl) {
                        window.location.href = pendingRedirectUrl;
                    } else {
                        window.location.reload();
                    }
                } else {
                    errEl.innerText = data.message || "Authentication failed.";
                    errEl.classList.remove('hidden');
                    submitBtn.disabled = false;
                    submitBtn.innerText = action === 'login' ? "Sign In" : "Create Account";
                }
            } catch (err) {
                errEl.innerText = "Connection error. Please try again.";
                errEl.classList.remove('hidden');
                submitBtn.disabled = false;
                submitBtn.innerText = action === 'login' ? "Sign In" : "Create Account";
            }
        }

        // --- PROPERTY DETAIL GATE ---
        function openPropertyDetail(propId) {
            const targetUrl = `/property/${propId}/`;
            if (!isAuthenticated) {
                openAuthModal(true, targetUrl);
                return;
            }
            window.location.href = targetUrl;
        }

        // --- IN-SECTION FILTER UI ---
        function setFilterChip(group, val, btn) {
            document.getElementById(`f-${group}`).value = val;
            document.querySelectorAll(`.filter-chip[data-group="${group}"]`).forEach(el => {
                el.classList.remove('filter-pill-active');
                el.classList.add('bg-white', 'dark:bg-slate-900', 'text-slate-600', 'dark:text-slate-300');
            });
            btn.classList.add('filter-pill-active');
            btn.classList.remove('bg-white', 'dark:bg-slate-900', 'text-slate-600', 'dark:text-slate-300');
        }

        function toggleLocalityDropdown() {
            const panel = document.getElementById('f-area-panel');
            const chevron = document.getElementById('f-area-chevron');
            panel.classList.toggle('hidden');
            chevron.classList.toggle('rotate-180');
        }

        function renderLocalityOptions(filterText = '') {
            const container = document.getElementById('f-area-options');
            const currentVal = document.getElementById('f-area').value;
            const query = filterText.toLowerCase().trim();

            let items = [`<button type="button" onclick="selectLocality('')" class="w-full text-left px-3.5 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-800 font-semibold ${currentVal === '' ? 'text-blue-600 bg-blue-50/50 dark:bg-slate-800' : 'text-slate-700 dark:text-slate-200'}">All Areas</button>`];
            uniqueAreas.filter(a => a.toLowerCase().includes(query)).forEach(area => {
                const active = currentVal === area;
                items.push(`<button type="button" onclick="selectLocality('${area.replace(/'/g, "\\'")}')" class="w-full text-left px-3.5 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-800 font-semibold ${active ? 'text-blue-600 bg-blue-50/50 dark:bg-slate-800' : 'text-slate-700 dark:text-slate-200'}">${area}</button>`);
            });
            container.innerHTML = items.join('');
        }

        function filterLocalityOptions(text) {
            renderLocalityOptions(text);
        }

        function selectLocality(val) {
            document.getElementById('f-area').value = val;
            document.getElementById('f-area-label').innerText = val || 'All Areas';
            document.getElementById('f-area-panel').classList.add('hidden');
            document.getElementById('f-area-chevron').classList.remove('rotate-180');
            renderLocalityOptions(document.getElementById('f-area-search').value);
        }

        function toggleFilterModal(show) {
            const modal = document.getElementById('filter-modal');
            const sheet = document.getElementById('filter-sheet');
            if (show) {
                modal.classList.remove('hidden'); modal.classList.add('flex');
                setTimeout(() => sheet.classList.remove('translate-y-full'), 10);
            } else {
                sheet.classList.add('translate-y-full');
                setTimeout(() => { modal.classList.add('hidden'); modal.classList.remove('flex'); }, 300);
            }
        }

        function applyFiltersAndCloseModal() {
            applyFilters();
            toggleFilterModal(false);
        }

        async function toggleFavorite(e, propId) {
            e.stopPropagation();
            if (!isAuthenticated) { openAuthModal(true); return; }

            const btn = e.currentTarget;
            const icon = btn.querySelector('i');
            const isAdding = !userFavorites.includes(propId);
            if (isAdding) {
                icon.className = "fa-solid fa-heart text-rose-500 scale-110 transition-transform";
                userFavorites.push(propId);
            } else {
                icon.className = "fa-regular fa-heart text-white transition-transform";
                userFavorites = userFavorites.filter(id => id !== propId);
                if (showingFavoritesOnly) applyFilters();
            }
            try {
                await fetch('/api/favorite/toggle/', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken},
                    body: JSON.stringify({property_id: propId})
                });
            } catch (e) {}
        }

        function showFavoritesOnly() {
            if (!isAuthenticated) { openAuthModal(true); return; }
            showingFavoritesOnly = true;
            document.getElementById('listing-count').innerText = "My Saved Properties";
            if (document.getElementById('nav-home')) document.getElementById('nav-home').classList.remove('nav-item-active');
            if (document.getElementById('nav-fav')) document.getElementById('nav-fav').classList.add('nav-item-active');
            applyFilters();
        }

        function toggleTheme() {
            document.documentElement.classList.toggle('dark');
            localStorage.theme = document.documentElement.classList.contains('dark') ? 'dark' : 'light';
        }

        function resetFilters() {
            showingFavoritesOnly = false;
            document.getElementById('listing-count').innerText = "Discover Properties";
            document.getElementById('main-search').value = "";
            document.getElementById('f-area').value = "";
            document.getElementById('f-area-label').innerText = "All Areas";
            document.getElementById('f-area-search').value = "";
            renderLocalityOptions();

            ['bhk', 'furnish', 'tenant', 'building'].forEach(group => {
                const defaultBtn = document.querySelector(`.filter-chip[data-group="${group}"]`);
                if (defaultBtn) setFilterChip(group, '', defaultBtn);
            });
            const sortDefault = document.querySelector('.filter-chip[data-group="sort"]');
            if (sortDefault) setFilterChip('sort', 'newest', sortDefault);

            if (document.getElementById('nav-home')) document.getElementById('nav-home').classList.add('nav-item-active');
            if (document.getElementById('nav-fav')) document.getElementById('nav-fav').classList.remove('nav-item-active');

            applyFilters();
        }

        function applyFilters() {
            const area = document.getElementById('f-area').value;
            const bhk = document.getElementById('f-bhk').value;
            const tenant = document.getElementById('f-tenant').value;
            const furnish = document.getElementById('f-furnish').value;
            const building = document.getElementById('f-building').value;
            const sort = document.getElementById('f-sort').value;
            const search = document.getElementById('main-search').value.toLowerCase().trim();

            let filtered = allProperties.filter(p => {
                if (showingFavoritesOnly && !userFavorites.includes(p.id)) return false;
                if (area && p.area !== area) return false;
                if (building && p.buildingType !== building) return false;
                if (bhk) {
                    if (bhk === '4') { if (p.bhk < 4) return false; }
                    else if (p.bhk.toString() !== bhk) return false;
                }
                if (furnish && p.furnishing !== furnish) return false;
                if (tenant === 'family' && !p.tenantInfo.isFamily) return false;
                if (tenant === 'bachelor_boy' && !p.tenantInfo.isBoy) return false;
                if (tenant === 'bachelor_girl' && !p.tenantInfo.isGirl) return false;

                if (search) {
                    const matchTitle = p.title.toLowerCase().includes(search);
                    const matchLoc = p.location.toLowerCase().includes(search);
                    const matchArea = p.area.toLowerCase().includes(search);
                    const matchType = p.buildingTypeLabel.toLowerCase().includes(search);
                    if (!matchTitle && !matchLoc && !matchArea && !matchType) return false;
                }
                return true;
            });

            if (sort === 'price_low') filtered.sort((a, b) => a.price - b.price);
            else if (sort === 'price_high') filtered.sort((a, b) => b.price - a.price);
            else filtered.sort((a, b) => b.timestamp - a.timestamp);

            renderGrid(filtered);
        }

        function renderGrid(props) {
            const grid = document.getElementById('grid');
            if (!showingFavoritesOnly) document.getElementById('listing-count').innerText = `${props.length} Properties`;

            if (props.length === 0) {
                grid.innerHTML = `
                    <div class="col-span-full py-20 flex flex-col items-center justify-center text-center opacity-60">
                        <i class="fa-solid fa-house-circle-xmark text-5xl mb-4 text-slate-300 dark:text-slate-700"></i>
                        <p class="text-sm font-bold text-slate-500 uppercase tracking-widest">No properties match your criteria</p>
                    </div>`;
                return;
            }

            grid.innerHTML = props.map(p => {
                const firstMedia = p.media && p.media.length > 0 ? p.media[0] : { url: 'https://placehold.co/400x300/e2e8f0/475569?text=No+Image', type: 'IMAGE' };
                const mediaHtml = firstMedia.type === 'VIDEO'
                    ? `<video src="${firstMedia.url}" muted autoplay loop playsinline class="media-preview"></video>`
                    : `<img src="${firstMedia.url}" class="media-preview" alt="${p.title}" loading="lazy">`;
                const isFav = userFavorites.includes(p.id);
                const heartClass = isFav ? "fa-solid fa-heart text-rose-500" : "fa-regular fa-heart text-white";

                return `
                    <div class="property-card bg-white dark:bg-slate-900 rounded-[1.5rem] overflow-hidden border border-slate-100 dark:border-slate-800 shadow-sm flex flex-col relative cursor-pointer" onclick="openPropertyDetail(${p.id})">
                        <div class="aspect-[4/3] w-full overflow-hidden relative bg-slate-100 dark:bg-slate-800 group">
                            ${mediaHtml}
                            <div class="absolute inset-0 card-image-overlay opacity-80 group-hover:opacity-100 transition-opacity"></div>

                            <div class="absolute top-3 left-3 flex flex-wrap gap-1.5 z-10 pr-10">
                                <span class="bg-blue-600/90 backdrop-blur text-white text-[10px] font-bold px-2.5 py-1 rounded-md shadow-sm">${p.bhk} BHK</span>
                                <span class="bg-indigo-600/90 backdrop-blur text-white text-[10px] font-bold px-2.5 py-1 rounded-md shadow-sm uppercase">${p.buildingTypeLabel}</span>
                                <span class="bg-black/40 backdrop-blur text-white text-[10px] font-bold px-2.5 py-1 rounded-md shadow-sm border border-white/10 uppercase">${p.furnishing}</span>
                            </div>

                            <button class="absolute top-3 right-3 z-20 w-8 h-8 flex items-center justify-center bg-black/25 backdrop-blur-md rounded-full hover:bg-black/45 transition-colors" onclick="toggleFavorite(event, ${p.id})">
                                <i class="${heartClass} text-sm"></i>
                            </button>

                            <div class="absolute bottom-3 left-3 right-3 z-10 flex justify-between items-end">
                                <div>
                                    <p class="text-white/80 text-[10px] font-bold uppercase tracking-wider mb-0.5">Monthly Rent</p>
                                    <p class="text-white font-black text-xl leading-none">₹${p.price.toLocaleString('en-IN')}</p>
                                </div>
                                <span class="text-white/60 text-[10px] font-semibold">${p.dateAdded}</span>
                            </div>
                        </div>
                        <div class="p-4 flex flex-col flex-1 bg-white dark:bg-slate-900">
                            <h3 class="text-sm font-extrabold text-slate-900 dark:text-white line-clamp-1 mb-1">${p.title}</h3>
                            <div class="flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
                                <i class="fas fa-location-dot text-blue-500 text-[10px]"></i>
                                <span class="text-xs font-semibold truncate">${p.location}, ${p.area}</span>
                            </div>
                        </div>
                    </div>`;
            }).join('');
        }

        window.addEventListener('DOMContentLoaded', () => {
            uniqueAreas = [...new Set(allProperties.map(p => p.area).filter(Boolean))].sort();
            renderLocalityOptions();

            const params = new URLSearchParams(window.location.search);
            if (params.get('favorites') === '1' && isAuthenticated) {
                showFavoritesOnly();
            } else {
                applyFilters();
            }

            // Login prompt behavior
            if (!isAuthenticated) {
                const loginRequired = params.get('login_required') === '1';
                const nextUrl = params.get('next');
                if (loginRequired) {
                    openAuthModal(true, nextUrl);
                } else if (!sessionStorage.getItem('vh_login_prompt_seen')) {
                    sessionStorage.setItem('vh_login_prompt_seen', '1');
                    setTimeout(() => openAuthModal(false), 350);
                }
            }
        });
    </script>
</body>
</html>
```

---

### 6. `templates/profile.html` *(NEW)*
```html
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <title>VH Rentals | My Profile</title>

    <style>
        html { opacity: 0; transition: opacity 0.2s ease-in-out; }
        html.tw-loaded { opacity: 1; }
    </style>
    <script>
        if (localStorage.theme === 'dark') document.documentElement.classList.add('dark');
        window.tailwind = {
            config: {
                darkMode: 'class',
                theme: { extend: { colors: { primary: '#2563eb', secondary: '#64748b', accent: '#f59e0b', whatsapp: '#25D366' } } }
            }
        };
    </script>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        (function() {
            var revealed = false;
            function reveal() { if (!revealed) { revealed = true; document.documentElement.classList.add('tw-loaded'); } }
            var observer = new MutationObserver(function() {
                var styles = document.head.querySelectorAll('style');
                for (var i = 0; i < styles.length; i++) {
                    if (styles[i].textContent && styles[i].textContent.indexOf('--tw-') !== -1) {
                        observer.disconnect(); requestAnimationFrame(reveal); break;
                    }
                }
            });
            observer.observe(document.head, { childList: true, subtree: true });
            window.addEventListener('load', function() { setTimeout(reveal, 50); });
            setTimeout(reveal, 450);
        })();
    </script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        body { font-family: 'Plus Jakarta Sans', sans-serif; -webkit-tap-highlight-color: transparent; }
    </style>
</head>
<body class="bg-[#f8fafc] dark:bg-slate-950 text-slate-900 dark:text-slate-100 antialiased pb-24 md:pb-12">

    <!-- Toast Notification -->
    <div id="profile-toast" class="fixed bottom-24 left-1/2 -translate-x-1/2 z-50 bg-slate-900 dark:bg-white text-white dark:text-slate-900 px-6 py-3 rounded-full shadow-2xl text-xs font-bold flex items-center gap-2 transition-all duration-300 translate-y-10 opacity-0 pointer-events-none">
        <i class="fa-solid fa-circle-check text-emerald-500"></i>
        <span id="profile-toast-msg">Profile updated!</span>
    </div>

    <!-- Header -->
    <header class="sticky top-0 z-40 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl border-b border-slate-200/50 dark:border-slate-800">
        <div class="max-w-3xl mx-auto px-4 h-16 flex justify-between items-center">
            <a href="{% url 'home' %}" class="flex items-center gap-2 text-sm font-bold text-slate-600 dark:text-slate-300 hover:text-blue-600 transition-colors">
                <i class="fa-solid fa-arrow-left"></i>
                <span>Back to Explore</span>
            </a>
            <h1 class="font-extrabold text-base text-slate-800 dark:text-white">My Profile</h1>
            <button onclick="toggleTheme()" class="w-9 h-9 flex items-center justify-center bg-slate-100 dark:bg-slate-800 rounded-full text-slate-600 dark:text-slate-300">
                <i class="fa-solid fa-moon"></i>
            </button>
        </div>
    </header>

    <main class="max-w-3xl mx-auto px-4 pt-6 space-y-6">

        <!-- Profile Header Card -->
        <div class="bg-white dark:bg-slate-900 rounded-[2rem] p-6 border border-slate-100 dark:border-slate-800 shadow-sm flex flex-col sm:flex-row items-center gap-5">
            <div class="w-20 h-20 rounded-3xl bg-gradient-to-br from-blue-600 to-indigo-700 text-white flex items-center justify-center text-3xl font-black shadow-lg shadow-blue-500/20 shrink-0">
                {{ profile_name|slice:":1"|upper }}
            </div>
            <div class="flex-1 text-center sm:text-left">
                <h2 class="text-xl font-extrabold text-slate-900 dark:text-white">{{ profile_name }}</h2>
                <p class="text-xs font-semibold text-slate-500 dark:text-slate-400 mt-0.5">@{{ request.user.username }}{% if profile_phone %} • {{ profile_phone }}{% endif %}</p>
                <div class="flex flex-wrap justify-center sm:justify-start gap-2 mt-3">
                    <a href="{% url 'home' %}?favorites=1" class="px-3 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-900/20 text-rose-600 dark:text-rose-400 text-xs font-bold flex items-center gap-1.5">
                        <i class="fa-solid fa-heart"></i> {{ fav_count }} Saved
                    </a>
                    <a href="{% url 'owner_index' %}" class="px-3 py-1.5 rounded-xl bg-indigo-50 dark:bg-indigo-900/20 text-indigo-600 dark:text-indigo-400 text-xs font-bold flex items-center gap-1.5">
                        <i class="fa-solid fa-building"></i> {{ my_prop_count }} My Properties
                    </a>
                </div>
            </div>
        </div>

        <!-- Owner / Agent Direct Portal Card -->
        <div class="bg-gradient-to-br from-blue-600 to-indigo-700 rounded-[2rem] p-6 text-white shadow-xl shadow-blue-500/20 flex flex-col sm:flex-row items-center justify-between gap-4">
            <div class="text-center sm:text-left">
                <span class="inline-block px-2.5 py-1 rounded-lg bg-white/15 text-[10px] font-extrabold uppercase tracking-wider mb-2">Owner & Agent Mode</span>
                <h3 class="text-lg font-extrabold leading-tight">Want to list or manage properties?</h3>
                <p class="text-xs text-blue-100 mt-1">Open your Owner / Agent dashboard to add and manage your listings.</p>
            </div>
            <a href="{% url 'owner_index' %}" class="shrink-0 w-full sm:w-auto text-center bg-white text-blue-700 hover:bg-blue-50 px-6 py-3.5 rounded-2xl font-extrabold text-sm shadow-lg transition-transform active:scale-95 flex items-center justify-center gap-2">
                <i class="fa-solid fa-user-tie"></i>
                <span>Owner / Agent Login</span>
            </a>
        </div>

        <!-- Edit Personal Details & Preferences -->
        <div class="bg-white dark:bg-slate-900 rounded-[2rem] p-6 md:p-8 border border-slate-100 dark:border-slate-800 shadow-sm">
            <h3 class="text-base font-extrabold mb-5 flex items-center gap-2">
                <i class="fa-solid fa-user-pen text-blue-600"></i>
                <span>Account Details & Preferences</span>
            </h3>

            <form onsubmit="handleProfileSave(event)" class="space-y-4">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Full Name</label>
                        <input type="text" id="prof-name" required value="{{ profile_name }}" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Mobile Number</label>
                        <input type="tel" id="prof-phone" required maxlength="13" value="{{ profile_phone }}" placeholder="10-digit mobile" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                    </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Preferred Area</label>
                        <input type="text" id="prof-area" value="{{ customer.area|default:'' }}" placeholder="e.g. Satellite" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Preferred BHK</label>
                        <select id="prof-bhk" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                            <option value="">Any BHK</option>
                            {% for val, label in bhk_choices %}
                                <option value="{{ val }}" {% if customer.bhk == val %}selected{% endif %}>{{ label }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Tenant Type</label>
                        <select id="prof-tenant" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                            <option value="">Any</option>
                            {% for val, label in tenant_types %}
                                <option value="{{ val }}" {% if customer.tenant_type == val %}selected{% endif %}>{{ label }}</option>
                            {% endfor %}
                        </select>
                    </div>
                </div>

                <p id="prof-error" class="text-xs font-bold text-rose-500 hidden"></p>

                <div class="pt-3 flex flex-col sm:flex-row gap-3">
                    <button type="submit" id="save-prof-btn" class="flex-1 bg-slate-900 dark:bg-white text-white dark:text-slate-900 font-bold py-3.5 rounded-xl shadow-lg transition-transform active:scale-95">
                        Save Changes
                    </button>
                    <a href="{% url 'api_logout' %}" class="sm:w-44 text-center border-2 border-rose-200 dark:border-rose-900/60 text-rose-500 font-bold py-3.5 rounded-xl hover:bg-rose-50 dark:hover:bg-rose-900/20 transition-all">
                        <i class="fa-solid fa-right-from-bracket mr-1.5"></i> Log Out
                    </a>
                </div>
            </form>
        </div>
    </main>

    <!-- Mobile Bottom Navigation -->
    <div class="md:hidden fixed bottom-0 left-0 right-0 bg-white/95 dark:bg-slate-900/95 backdrop-blur-xl border-t border-slate-200 dark:border-slate-800 z-50 px-6 py-2">
        <div class="flex justify-around items-center text-[10px] font-bold text-slate-400">
            <a href="{% url 'home' %}" class="flex flex-col items-center gap-1 p-2 hover:text-blue-600 transition-colors">
                <i class="fa-solid fa-house text-lg mb-0.5"></i><span>Explore</span>
            </a>
            <a href="{% url 'home' %}?favorites=1" class="flex flex-col items-center gap-1 p-2 hover:text-rose-500 transition-colors">
                <i class="fa-solid fa-heart text-lg mb-0.5"></i><span>Saved</span>
            </a>
            <a href="{% url 'profile' %}" class="flex flex-col items-center gap-1 p-2 text-blue-600 dark:text-blue-400 font-extrabold">
                <i class="fa-solid fa-user text-lg mb-0.5"></i><span>Profile</span>
            </a>
        </div>
    </div>

    <script>
        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

        function toggleTheme() {
            document.documentElement.classList.toggle('dark');
            localStorage.theme = document.documentElement.classList.contains('dark') ? 'dark' : 'light';
        }

        function showToast(msg) {
            const toast = document.getElementById('profile-toast');
            document.getElementById('profile-toast-msg').innerText = msg;
            toast.classList.remove('translate-y-10', 'opacity-0');
            setTimeout(() => toast.classList.add('translate-y-10', 'opacity-0'), 2800);
        }

        async function handleProfileSave(e) {
            e.preventDefault();
            const btn = document.getElementById('save-prof-btn');
            const err = document.getElementById('prof-error');
            err.classList.add('hidden');
            btn.disabled = true;
            btn.innerText = "Saving...";

            try {
                const res = await fetch('/api/auth/profile/update/', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken},
                    body: JSON.stringify({
                        name: document.getElementById('prof-name').value.trim(),
                        phone: document.getElementById('prof-phone').value.trim(),
                        area: document.getElementById('prof-area').value.trim(),
                        bhk: document.getElementById('prof-bhk').value,
                        tenant_type: document.getElementById('prof-tenant').value
                    })
                });
                const data = await res.json();
                if (data.status === 'success') {
                    showToast("Profile updated successfully!");
                } else {
                    err.innerText = data.message || "Could not update profile.";
                    err.classList.remove('hidden');
                }
            } catch (error) {
                err.innerText = "Network error while saving.";
                err.classList.remove('hidden');
            } finally {
                btn.disabled = false;
                btn.innerText = "Save Changes";
            }
        }
    </script>
</body>
</html>
```

---

### 7. `templates/owner_index.html` *(NEW)*
```html
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <title>VH Rentals | My Properties (Owner & Agent)</title>

    <style>
        html { opacity: 0; transition: opacity 0.2s ease-in-out; }
        html.tw-loaded { opacity: 1; }
    </style>
    <script>
        if (localStorage.theme === 'dark') document.documentElement.classList.add('dark');
        window.tailwind = {
            config: {
                darkMode: 'class',
                theme: { extend: { colors: { primary: '#2563eb', secondary: '#64748b', accent: '#f59e0b', whatsapp: '#25D366' } } }
            }
        };
    </script>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        (function() {
            var revealed = false;
            function reveal() { if (!revealed) { revealed = true; document.documentElement.classList.add('tw-loaded'); } }
            var observer = new MutationObserver(function() {
                var styles = document.head.querySelectorAll('style');
                for (var i = 0; i < styles.length; i++) {
                    if (styles[i].textContent && styles[i].textContent.indexOf('--tw-') !== -1) {
                        observer.disconnect(); requestAnimationFrame(reveal); break;
                    }
                }
            });
            observer.observe(document.head, { childList: true, subtree: true });
            window.addEventListener('load', function() { setTimeout(reveal, 50); });
            setTimeout(reveal, 450);
        })();
    </script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        body { font-family: 'Plus Jakarta Sans', sans-serif; -webkit-tap-highlight-color: transparent; }
        .hide-scrollbar::-webkit-scrollbar { display: none; }
        .hide-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
        .property-card { transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1); }
        @media (min-width: 768px) {
            .property-card:hover { transform: translateY(-6px); box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04); }
        }
        .card-image-overlay { background: linear-gradient(180deg, rgba(0,0,0,0.4) 0%, rgba(0,0,0,0) 40%, rgba(0,0,0,0.65) 100%); }
        .media-preview { width: 100%; height: 100%; object-fit: cover; }
        .nav-item-active { color: #2563eb; font-weight: 700; }
        .dark .nav-item-active { color: #60a5fa; }
        .filter-pill-active { background-color: #2563eb; color: #ffffff; border-color: #2563eb; }
    </style>
</head>
<body class="bg-[#f8fafc] dark:bg-slate-950 text-slate-900 dark:text-slate-100 antialiased pb-24 md:pb-10">

    <!-- Delete Confirmation Modal -->
    <div id="delete-modal" class="fixed inset-0 z-[210] bg-black/60 backdrop-blur-sm hidden items-center justify-center p-4">
        <div class="bg-white dark:bg-slate-900 rounded-[2rem] p-6 max-w-sm w-full border border-slate-100 dark:border-slate-800 shadow-2xl text-center">
            <div class="w-12 h-12 mx-auto rounded-2xl bg-rose-50 dark:bg-rose-900/20 text-rose-500 flex items-center justify-center text-xl mb-3">
                <i class="fa-solid fa-trash-can"></i>
            </div>
            <h3 class="font-extrabold text-lg">Delete Property?</h3>
            <p id="delete-prop-name" class="text-xs text-slate-500 dark:text-slate-400 mt-1">This will permanently remove your listing.</p>
            <div class="flex gap-3 mt-6">
                <button onclick="closeDeleteModal()" class="flex-1 py-3 rounded-xl bg-slate-100 dark:bg-slate-800 font-bold text-sm text-slate-600 dark:text-slate-300">Cancel</button>
                <button onclick="confirmDeleteProperty()" id="confirm-del-btn" class="flex-1 py-3 rounded-xl bg-rose-600 text-white font-bold text-sm shadow-lg shadow-rose-500/30">Delete</button>
            </div>
        </div>
    </div>

    <!-- In-Section Filter Bottom Sheet -->
    <div id="filter-modal" class="fixed inset-0 z-[200] hidden flex-col justify-end md:justify-center md:items-center transition-opacity">
        <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" onclick="toggleFilterModal(false)"></div>
        <div id="filter-sheet" class="relative bg-white dark:bg-slate-900 w-full md:w-[460px] rounded-t-[2rem] md:rounded-[2rem] p-6 transition-transform translate-y-full duration-300 flex flex-col max-h-[86vh] overflow-hidden">
            <div class="flex justify-between items-center mb-5 shrink-0">
                <h3 class="font-extrabold text-xl">Filter My Properties</h3>
                <button onclick="toggleFilterModal(false)" class="w-8 h-8 bg-slate-100 dark:bg-slate-800 rounded-full flex items-center justify-center text-slate-500"><i class="fa-solid fa-times"></i></button>
            </div>

            <div class="space-y-5 overflow-y-auto hide-scrollbar flex-1 pb-4">
                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">Sort By</label>
                    <input type="hidden" id="f-sort" value="newest">
                    <div class="grid grid-cols-3 gap-2">
                        <button type="button" onclick="setFilterChip('sort', 'newest', this)" data-group="sort" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active">Newest</button>
                        <button type="button" onclick="setFilterChip('sort', 'price_low', this)" data-group="sort" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">Low → High</button>
                        <button type="button" onclick="setFilterChip('sort', 'price_high', this)" data-group="sort" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">High → Low</button>
                    </div>
                </div>

                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">Property Type</label>
                    <input type="hidden" id="f-building" value="">
                    <div class="flex flex-wrap gap-2">
                        <button type="button" onclick="setFilterChip('building', '', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active">Any</button>
                        <button type="button" onclick="setFilterChip('building', 'FLAT', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">Flat</button>
                        <button type="button" onclick="setFilterChip('building', 'HOUSE', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">House</button>
                        <button type="button" onclick="setFilterChip('building', 'BUNGLOW', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">Bungalow</button>
                        <button type="button" onclick="setFilterChip('building', 'TENNAMENT', this)" data-group="building" class="filter-chip py-1.5 px-3 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">Tenement</button>
                    </div>
                </div>

                <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                    <label class="text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-2.5 block">Furnishing</label>
                    <input type="hidden" id="f-furnish" value="">
                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
                        <button type="button" onclick="setFilterChip('furnish', '', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 filter-pill-active">Any</button>
                        <button type="button" onclick="setFilterChip('furnish', 'FULL', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">Full</button>
                        <button type="button" onclick="setFilterChip('furnish', 'SEMI', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">Semi</button>
                        <button type="button" onclick="setFilterChip('furnish', 'UNFURNISHED', this)" data-group="furnish" class="filter-chip py-2 px-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300">Unfurnished</button>
                    </div>
                </div>
            </div>

            <div class="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800 flex gap-3 shrink-0">
                <button onclick="resetFilters(); toggleFilterModal(false)" class="flex-1 py-3.5 rounded-xl bg-slate-100 dark:bg-slate-800 font-bold text-slate-600 dark:text-slate-300">Clear</button>
                <button onclick="applyFilters(); toggleFilterModal(false)" class="flex-[2] py-3.5 rounded-xl bg-blue-600 text-white font-bold shadow-lg shadow-blue-500/30">Show Results</button>
            </div>
        </div>
    </div>

    <!-- Top Navigation -->
    <header class="sticky top-0 z-50 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl border-b border-slate-200/50 dark:border-slate-800">
        <div class="max-w-7xl mx-auto px-4 h-16 flex justify-between items-center">
            <div class="flex items-center gap-2.5 cursor-pointer" onclick="window.location.href='{% url 'owner_index' %}'">
                <div class="w-9 h-9 bg-gradient-to-br from-blue-600 to-indigo-700 rounded-xl flex items-center justify-center text-white font-black shadow-lg shadow-blue-500/20 text-lg tracking-tighter">VH</div>
                <div>
                    <span class="font-extrabold text-lg tracking-tight text-slate-800 dark:text-white leading-none block">Partner</span>
                    <span class="text-[10px] font-bold text-blue-600 dark:text-blue-400 uppercase tracking-widest">Owner / Agent</span>
                </div>
            </div>

            <!-- Desktop Links -->
            <div class="hidden md:flex items-center gap-5">
                <a href="{% url 'owner_index' %}" class="text-sm font-extrabold text-blue-600 dark:text-blue-400">My Properties</a>
                <a href="{% url 'home' %}" class="text-sm font-semibold text-slate-500 dark:text-slate-300 hover:text-blue-600 transition-colors">Tenant Explore</a>

                <div class="h-5 w-[1px] bg-slate-200 dark:bg-slate-700 mx-1"></div>
                <button onclick="toggleTheme()" class="text-slate-400 hover:text-blue-600 transition-colors"><i class="fa-solid fa-moon text-lg"></i></button>

                <a href="{% url 'owner_add_property' %}" class="bg-blue-600 hover:bg-blue-700 text-white px-5 py-2 rounded-full text-sm font-bold shadow-md shadow-blue-500/20 transition-all flex items-center gap-2">
                    <i class="fa-solid fa-plus"></i> Add Property
                </a>
                <a href="{% url 'profile' %}" class="bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-white px-5 py-2 rounded-full text-sm font-bold hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors flex items-center gap-2">
                    <i class="fa-solid fa-user-circle"></i> Profile
                </a>
            </div>

            <!-- Mobile Right Actions -->
            <div class="flex md:hidden items-center gap-2">
                <a href="{% url 'home' %}" class="px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 text-[11px] font-bold text-slate-600 dark:text-slate-300">Explore</a>
                <button onclick="toggleTheme()" class="w-9 h-9 flex items-center justify-center bg-slate-100 dark:bg-slate-800 rounded-full text-slate-600 dark:text-slate-300">
                    <i class="fa-solid fa-moon"></i>
                </button>
            </div>
        </div>

        <!-- Search Bar -->
        <div class="bg-white/90 dark:bg-slate-900/90 border-t border-slate-200/50 dark:border-slate-800 px-4 py-3 shadow-sm relative z-40">
            <div class="max-w-3xl mx-auto flex gap-2">
                <div class="relative flex-1">
                    <i class="fa-solid fa-search absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-sm"></i>
                    <input type="text" id="main-search" oninput="applyFilters()" placeholder="Search your listed properties..." class="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-sm font-medium outline-none focus:ring-2 focus:ring-blue-500 transition-all">
                </div>
                <button onclick="toggleFilterModal(true)" class="w-11 h-11 shrink-0 flex items-center justify-center bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 rounded-xl transition-transform active:scale-95">
                    <i class="fa-solid fa-sliders"></i>
                </button>
            </div>
        </div>
    </header>

    <!-- Main Content -->
    <main class="pt-6 px-4 max-w-7xl mx-auto">
        <div class="flex justify-between items-center mb-6">
            <div>
                <h1 id="listing-count" class="text-lg md:text-xl font-extrabold text-slate-800 dark:text-white">My Properties</h1>
                <p class="text-xs text-slate-500 dark:text-slate-400 font-medium">Manage listings posted by you</p>
            </div>
            <a href="{% url 'owner_add_property' %}" class="md:hidden bg-blue-600 text-white px-4 py-2 rounded-xl text-xs font-bold shadow-md flex items-center gap-1.5">
                <i class="fa-solid fa-plus"></i> Add
            </a>
        </div>

        <div id="grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 transition-all duration-300">
            <!-- Injected via JS -->
        </div>
    </main>

    <!-- Mobile Bottom Navigation: My Properties, Add, Profile -->
    <div class="md:hidden fixed bottom-0 left-0 right-0 bg-white/95 dark:bg-slate-900/95 backdrop-blur-xl border-t border-slate-200 dark:border-slate-800 z-50 px-6 py-2 shadow-[0_-10px_40px_rgba(0,0,0,0.05)]">
        <div class="flex justify-around items-center text-[10px] font-bold text-slate-400">
            <a href="{% url 'owner_index' %}" class="flex flex-col items-center gap-1 p-2 nav-item-active transition-colors">
                <i class="fa-solid fa-building text-lg mb-0.5"></i><span>My Properties</span>
            </a>
            <a href="{% url 'owner_add_property' %}" class="flex flex-col items-center gap-1 p-2 hover:text-blue-600 transition-colors">
                <i class="fa-solid fa-circle-plus text-lg mb-0.5 text-blue-600 dark:text-blue-400"></i><span>Add</span>
            </a>
            <a href="{% url 'profile' %}" class="flex flex-col items-center gap-1 p-2 hover:text-blue-600 transition-colors">
                <div class="w-6 h-6 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center text-slate-700 dark:text-slate-300 mb-0.5">
                    <i class="fa-solid fa-user text-xs"></i>
                </div>
                <span>Profile</span>
            </a>
        </div>
    </div>

    <script>
        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
        let deleteTargetId = null;

        let myProperties = [
            {% for property in properties %}
            {
                id: {{ property.id }},
                title: "{{ property.property_name|escapejs }}",
                location: "{{ property.location|escapejs }}",
                area: "{{ property.area|escapejs }}",
                price: {{ property.price|floatformat:0 }},
                bhk: parseInt("{{ property.property_name|escapejs }}".match(/\d+/)) || 2,
                furnishing: "{{ property.type }}",
                buildingType: "{{ property.building_type }}",
                buildingTypeLabel: "{{ property.get_building_type_display|escapejs }}",
                posterRole: "{{ property.get_poster_role_display|default:'Owner'|escapejs }}",
                dateAdded: "{{ property.created_at|date:'M d' }}",
                timestamp: new Date("{{ property.created_at|date:'c' }}").getTime(),
                media: [ {% for m in property.media.all %} { url: "{{ m.file.url }}", type: "{{ m.media_type }}" }, {% endfor %} ]
            },
            {% endfor %}
        ];

        function toggleTheme() {
            document.documentElement.classList.toggle('dark');
            localStorage.theme = document.documentElement.classList.contains('dark') ? 'dark' : 'light';
        }

        function setFilterChip(group, val, btn) {
            document.getElementById(`f-${group}`).value = val;
            document.querySelectorAll(`.filter-chip[data-group="${group}"]`).forEach(el => {
                el.classList.remove('filter-pill-active');
                el.classList.add('bg-white', 'dark:bg-slate-900', 'text-slate-600', 'dark:text-slate-300');
            });
            btn.classList.add('filter-pill-active');
            btn.classList.remove('bg-white', 'dark:bg-slate-900', 'text-slate-600', 'dark:text-slate-300');
        }

        function toggleFilterModal(show) {
            const modal = document.getElementById('filter-modal');
            const sheet = document.getElementById('filter-sheet');
            if (show) {
                modal.classList.remove('hidden'); modal.classList.add('flex');
                setTimeout(() => sheet.classList.remove('translate-y-full'), 10);
            } else {
                sheet.classList.add('translate-y-full');
                setTimeout(() => { modal.classList.add('hidden'); modal.classList.remove('flex'); }, 300);
            }
        }

        function resetFilters() {
            document.getElementById('main-search').value = "";
            ['furnish', 'building'].forEach(group => {
                const defaultBtn = document.querySelector(`.filter-chip[data-group="${group}"]`);
                if (defaultBtn) setFilterChip(group, '', defaultBtn);
            });
            const sortDefault = document.querySelector('.filter-chip[data-group="sort"]');
            if (sortDefault) setFilterChip('sort', 'newest', sortDefault);
            applyFilters();
        }

        function openDeleteModal(e, id, name) {
            e.stopPropagation();
            deleteTargetId = id;
            document.getElementById('delete-prop-name').innerText = `Delete "${name}" permanently?`;
            const m = document.getElementById('delete-modal');
            m.classList.remove('hidden');
            m.classList.add('flex');
        }

        function closeDeleteModal() {
            deleteTargetId = null;
            const m = document.getElementById('delete-modal');
            m.classList.add('hidden');
            m.classList.remove('flex');
        }

        async function confirmDeleteProperty() {
            if (!deleteTargetId) return;
            const btn = document.getElementById('confirm-del-btn');
            btn.disabled = true;
            btn.innerText = "Deleting...";
            try {
                const res = await fetch(`/owner/delete/${deleteTargetId}/`, {
                    method: 'POST',
                    headers: { 'X-CSRFToken': csrfToken, 'X-Requested-With': 'XMLHttpRequest' }
                });
                if (res.ok) {
                    myProperties = myProperties.filter(p => p.id !== deleteTargetId);
                    closeDeleteModal();
                    applyFilters();
                }
            } catch (err) {}
            btn.disabled = false;
            btn.innerText = "Delete";
        }

        function applyFilters() {
            const furnish = document.getElementById('f-furnish').value;
            const building = document.getElementById('f-building').value;
            const sort = document.getElementById('f-sort').value;
            const search = document.getElementById('main-search').value.toLowerCase().trim();

            let filtered = myProperties.filter(p => {
                if (building && p.buildingType !== building) return false;
                if (furnish && p.furnishing !== furnish) return false;
                if (search) {
                    if (!p.title.toLowerCase().includes(search) &&
                        !p.location.toLowerCase().includes(search) &&
                        !p.area.toLowerCase().includes(search)) return false;
                }
                return true;
            });

            if (sort === 'price_low') filtered.sort((a, b) => a.price - b.price);
            else if (sort === 'price_high') filtered.sort((a, b) => b.price - a.price);
            else filtered.sort((a, b) => b.timestamp - a.timestamp);

            renderGrid(filtered);
        }

        function renderGrid(props) {
            const grid = document.getElementById('grid');
            document.getElementById('listing-count').innerText = `My Properties (${props.length})`;

            if (props.length === 0) {
                grid.innerHTML = `
                    <div class="col-span-full py-16 px-4 bg-white dark:bg-slate-900 rounded-[2rem] border border-dashed border-slate-200 dark:border-slate-800 flex flex-col items-center justify-center text-center">
                        <div class="w-16 h-16 rounded-2xl bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 flex items-center justify-center text-2xl mb-4">
                            <i class="fa-solid fa-house-medical"></i>
                        </div>
                        <h3 class="text-base font-extrabold text-slate-800 dark:text-white">No Properties Found</h3>
                        <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 mb-5 max-w-xs">List your house, flat, bungalow, or tenement in minutes.</p>
                        <a href="{% url 'owner_add_property' %}" class="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-xl text-xs font-bold shadow-lg shadow-blue-500/25">
                            <i class="fa-solid fa-plus mr-1.5"></i> Add Your First Property
                        </a>
                    </div>`;
                return;
            }

            grid.innerHTML = props.map(p => {
                const firstMedia = p.media && p.media.length > 0 ? p.media[0] : { url: 'https://placehold.co/400x300/e2e8f0/475569?text=No+Image', type: 'IMAGE' };
                const mediaHtml = firstMedia.type === 'VIDEO'
                    ? `<video src="${firstMedia.url}" muted autoplay loop playsinline class="media-preview"></video>`
                    : `<img src="${firstMedia.url}" class="media-preview" alt="${p.title}" loading="lazy">`;

                return `
                    <div class="property-card bg-white dark:bg-slate-900 rounded-[1.5rem] overflow-hidden border border-slate-100 dark:border-slate-800 shadow-sm flex flex-col relative">
                        <div class="aspect-[4/3] w-full overflow-hidden relative bg-slate-100 dark:bg-slate-800 group cursor-pointer" onclick="window.location.href='/property/${p.id}/'">
                            ${mediaHtml}
                            <div class="absolute inset-0 card-image-overlay opacity-80 group-hover:opacity-100 transition-opacity"></div>

                            <div class="absolute top-3 left-3 flex flex-wrap gap-1.5 z-10">
                                <span class="bg-blue-600/90 backdrop-blur text-white text-[10px] font-bold px-2.5 py-1 rounded-md shadow-sm uppercase">${p.buildingTypeLabel}</span>
                                <span class="bg-emerald-600/90 backdrop-blur text-white text-[10px] font-bold px-2.5 py-1 rounded-md shadow-sm uppercase">${p.posterRole}</span>
                            </div>

                            <div class="absolute bottom-3 left-3 right-3 z-10 flex justify-between items-end">
                                <div>
                                    <p class="text-white/80 text-[10px] font-bold uppercase tracking-wider mb-0.5">Monthly Rent</p>
                                    <p class="text-white font-black text-xl leading-none">₹${p.price.toLocaleString('en-IN')}</p>
                                </div>
                                <span class="text-white/60 text-[10px] font-semibold">${p.dateAdded}</span>
                            </div>
                        </div>

                        <div class="p-4 flex flex-col flex-1 bg-white dark:bg-slate-900">
                            <h3 class="text-sm font-extrabold text-slate-900 dark:text-white line-clamp-1 mb-1">${p.title}</h3>
                            <div class="flex items-center gap-1.5 text-slate-500 dark:text-slate-400 mb-3">
                                <i class="fas fa-location-dot text-blue-500 text-[10px]"></i>
                                <span class="text-xs font-semibold truncate">${p.location}, ${p.area}</span>
                            </div>

                            <div class="mt-auto pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center gap-2">
                                <a href="/property/${p.id}/" class="flex-1 text-center py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-bold hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors">
                                    View
                                </a>
                                <a href="/owner/edit/${p.id}/" class="flex-1 text-center py-2 rounded-xl bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 text-xs font-bold hover:bg-blue-100 transition-colors">
                                    <i class="fa-solid fa-pen mr-1"></i> Edit
                                </a>
                                <button onclick="openDeleteModal(event, ${p.id}, '${p.title.replace(/'/g, "\\'")}')" class="w-9 h-9 rounded-xl bg-rose-50 dark:bg-rose-900/20 text-rose-500 flex items-center justify-center hover:bg-rose-100 transition-colors" title="Delete">
                                    <i class="fa-solid fa-trash-can text-xs"></i>
                                </button>
                            </div>
                        </div>
                    </div>`;
            }).join('');
        }

        window.addEventListener('DOMContentLoaded', () => applyFilters());
    </script>
</body>
</html>
```

---
Yes — my previous response got cut off mid-way inside `owner_add_property.html`. Here is the **complete** `templates/owner_add_property.html`, the remaining updated templates (`property_detail.html`, `dashboard.html`, `customers.html`, `owners.html`, `404.html`), and the **exact migration & run steps**.

---

### 8. `templates/owner_add_property.html` *(Complete File)*
```html
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <title>VH Rentals | {% if edit_property %}Edit{% else %}Add{% endif %} Property</title>

    <style>
        html { opacity: 0; transition: opacity 0.2s ease-in-out; }
        html.tw-loaded { opacity: 1; }
    </style>
    <script>
        if (localStorage.theme === 'dark') document.documentElement.classList.add('dark');
        window.tailwind = {
            config: {
                darkMode: 'class',
                theme: { extend: { colors: { primary: '#2563eb', secondary: '#64748b', accent: '#f59e0b', whatsapp: '#25D366' } } }
            }
        };
    </script>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        (function() {
            var revealed = false;
            function reveal() { if (!revealed) { revealed = true; document.documentElement.classList.add('tw-loaded'); } }
            var observer = new MutationObserver(function() {
                var styles = document.head.querySelectorAll('style');
                for (var i = 0; i < styles.length; i++) {
                    if (styles[i].textContent && styles[i].textContent.indexOf('--tw-') !== -1) {
                        observer.disconnect(); requestAnimationFrame(reveal); break;
                    }
                }
            });
            observer.observe(document.head, { childList: true, subtree: true });
            window.addEventListener('load', function() { setTimeout(reveal, 50); });
            setTimeout(reveal, 450);
        })();
    </script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        body { font-family: 'Plus Jakarta Sans', sans-serif; -webkit-tap-highlight-color: transparent; }
        .pill-active { border-color: #2563eb !important; background-color: #2563eb !important; color: #ffffff !important; }
        .role-card-active { border-color: #2563eb !important; background-color: rgba(37, 99, 235, 0.08) !important; }
        .amenity-card input:checked + div { border-color: #2563eb; background-color: rgba(37, 99, 235, 0.08); color: #2563eb; }
        .dark .amenity-card input:checked + div { color: #60a5fa; background-color: rgba(37, 99, 235, 0.2); }
    </style>
</head>
<body class="bg-[#f8fafc] dark:bg-slate-950 text-slate-900 dark:text-slate-100 antialiased pb-24 md:pb-12">

    <!-- Toast -->
    <div id="form-toast" class="fixed bottom-24 left-1/2 -translate-x-1/2 z-50 bg-slate-900 dark:bg-white text-white dark:text-slate-900 px-6 py-3 rounded-full shadow-2xl text-xs font-bold flex items-center gap-2 transition-all duration-300 translate-y-10 opacity-0 pointer-events-none">
        <i id="toast-icon" class="fa-solid fa-circle-check text-emerald-500"></i>
        <span id="toast-msg">Saved!</span>
    </div>

    <!-- Header -->
    <header class="sticky top-0 z-40 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl border-b border-slate-200/50 dark:border-slate-800">
        <div class="max-w-4xl mx-auto px-4 h-16 flex justify-between items-center">
            <a href="{% url 'owner_index' %}" class="flex items-center gap-2 text-sm font-bold text-slate-600 dark:text-slate-300 hover:text-blue-600 transition-colors">
                <i class="fa-solid fa-arrow-left"></i>
                <span>My Properties</span>
            </a>
            <h1 class="font-extrabold text-base text-slate-800 dark:text-white">{% if edit_property %}Edit Property{% else %}List New Property{% endif %}</h1>
            <button onclick="toggleTheme()" class="w-9 h-9 flex items-center justify-center bg-slate-100 dark:bg-slate-800 rounded-full text-slate-600 dark:text-slate-300">
                <i class="fa-solid fa-moon"></i>
            </button>
        </div>
    </header>

    <main class="max-w-4xl mx-auto px-4 pt-6">
        <form id="owner-property-form" onsubmit="submitOwnerProperty(event)" class="space-y-6">
            {% csrf_token %}
            <input type="hidden" name="property_id" value="{{ edit_property.id|default:'' }}">
            <input type="hidden" name="poster_index" id="poster-index" value="0">

            <!-- STEP 1: OWNER OR AGENT SELECTION -->
            <section id="role-section" class="bg-white dark:bg-slate-900 rounded-[2rem] p-6 md:p-8 border border-slate-100 dark:border-slate-800 shadow-sm">
                <div class="flex items-center gap-3 mb-4">
                    <span class="w-7 h-7 rounded-full bg-blue-600 text-white text-xs font-extrabold flex items-center justify-center">1</span>
                    <div>
                        <h2 class="text-base font-extrabold">Are you an Owner or Agent? <span class="text-rose-500">*</span></h2>
                        <p class="text-xs text-slate-500 dark:text-slate-400">Select your role first before filling property details</p>
                    </div>
                </div>

                <input type="hidden" name="poster_role" id="poster-role" value="{{ edit_property.poster_role|default:'' }}">
                <div class="grid grid-cols-2 gap-4">
                    <button type="button" onclick="selectRole('OWNER', this)" data-role-card="OWNER" class="role-card p-5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 text-left transition-all hover:border-blue-400">
                        <div class="w-11 h-11 rounded-xl bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 flex items-center justify-center text-lg mb-3">
                            <i class="fa-solid fa-house-user"></i>
                        </div>
                        <p class="font-extrabold text-sm">Property Owner</p>
                        <p class="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">I own this property</p>
                    </button>

                    <button type="button" onclick="selectRole('AGENT', this)" data-role-card="AGENT" class="role-card p-5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 text-left transition-all hover:border-blue-400">
                        <div class="w-11 h-11 rounded-xl bg-indigo-50 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400 flex items-center justify-center text-lg mb-3">
                            <i class="fa-solid fa-user-tie"></i>
                        </div>
                        <p class="font-extrabold text-sm">Real Estate Agent</p>
                        <p class="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">Listing on behalf of owner</p>
                    </button>
                </div>
            </section>

            <!-- STEP 2: BASIC INFORMATION -->
            <section class="bg-white dark:bg-slate-900 rounded-[2rem] p-6 md:p-8 border border-slate-100 dark:border-slate-800 shadow-sm space-y-5">
                <div class="flex items-center gap-3">
                    <span class="w-7 h-7 rounded-full bg-blue-600 text-white text-xs font-extrabold flex items-center justify-center">2</span>
                    <h2 class="text-base font-extrabold">Basic Information</h2>
                </div>

                <div>
                    <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Property Title / Name *</label>
                    <input type="text" name="property_name" required value="{{ edit_property.property_name|default:'' }}" placeholder="e.g. 2 BHK Spacious Flat near Metro" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                </div>

                <!-- Property Building Type: House, Flat, Bungalow, Tenement -->
                <div>
                    <label class="text-xs font-bold text-slate-500 uppercase tracking-wide mb-2 block">Property Type *</label>
                    <input type="hidden" name="building_type" id="building-type" value="{{ edit_property.building_type|default:'FLAT' }}">
                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                        {% for val, label in building_choices %}
                        <button type="button" onclick="selectBuildingType('{{ val }}', this)" data-btype="{{ val }}" class="btype-btn py-3 px-3 rounded-xl border-2 border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center justify-center gap-2 transition-all">
                            {% if val == 'HOUSE' %}<i class="fa-solid fa-house"></i>
                            {% elif val == 'FLAT' %}<i class="fa-solid fa-building"></i>
                            {% elif val == 'BUNGLOW' %}<i class="fa-solid fa-house-chimney"></i>
                            {% else %}<i class="fa-solid fa-city"></i>{% endif %}
                            <span>{{ label }}</span>
                        </button>
                        {% endfor %}
                    </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <!-- Furnishing Type -->
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide mb-1.5 block">Furnishing Status *</label>
                        <input type="hidden" name="type" id="furnish-type" value="{{ edit_property.type|default:'SEMI' }}">
                        <div class="grid grid-cols-3 gap-2">
                            <button type="button" onclick="selectFurnish('FULL', this)" data-furnish="FULL" class="furnish-btn py-2.5 px-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold transition-all">Full</button>
                            <button type="button" onclick="selectFurnish('SEMI', this)" data-furnish="SEMI" class="furnish-btn py-2.5 px-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold transition-all">Semi</button>
                            <button type="button" onclick="selectFurnish('UNFURNISHED', this)" data-furnish="UNFURNISHED" class="furnish-btn py-2.5 px-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold transition-all">Unfurnished</button>
                        </div>
                    </div>

                    <!-- Targeted Tenant (In-section Dropdown — stays inside container) -->
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide mb-1.5 block">Targeted Tenant *</label>
                        <input type="hidden" name="targeted_tenant" id="targeted-tenant" value="{{ tenant_combo|default:'ALL' }}">
                        <button type="button" onclick="toggleTenantDropdown()" class="w-full px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 flex items-center justify-between text-xs font-bold">
                            <span id="tenant-dropdown-label" class="truncate">Any (Family & Bachelors)</span>
                            <i id="tenant-dropdown-chevron" class="fa-solid fa-chevron-down text-[10px] text-slate-400 transition-transform"></i>
                        </button>
                        <div id="tenant-dropdown-panel" class="hidden mt-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 overflow-hidden divide-y divide-slate-100 dark:divide-slate-700 text-xs">
                            <button type="button" onclick="selectTenantOption('ALL', 'Any (Family & Bachelors)')" class="w-full text-left px-4 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-700 font-semibold">Any (Family & Bachelors)</button>
                            <button type="button" onclick="selectTenantOption('FAMILY', 'Family Only')" class="w-full text-left px-4 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-700 font-semibold">Family Only</button>
                            <button type="button" onclick="selectTenantOption('BACHELORS', 'Bachelors (Boys & Girls)')" class="w-full text-left px-4 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-700 font-semibold">Bachelors (Boys & Girls)</button>
                            <button type="button" onclick="selectTenantOption('BACHELOR_BOYS', 'Bachelor Boys Only')" class="w-full text-left px-4 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-700 font-semibold">Bachelor Boys Only</button>
                            <button type="button" onclick="selectTenantOption('BACHELOR_GIRLS', 'Bachelor Girls Only')" class="w-full text-left px-4 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-700 font-semibold">Bachelor Girls Only</button>
                            <button type="button" onclick="selectTenantOption('FAMILY_GIRLS', 'Family & Bachelor Girls')" class="w-full text-left px-4 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-700 font-semibold">Family & Bachelor Girls</button>
                            <button type="button" onclick="selectTenantOption('FAMILY_BOYS', 'Family & Bachelor Boys')" class="w-full text-left px-4 py-2.5 hover:bg-blue-50 dark:hover:bg-slate-700 font-semibold">Family & Bachelor Boys</button>
                        </div>
                    </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Area / Locality *</label>
                        <input type="text" name="area" required value="{{ edit_property.area|default:'' }}" placeholder="e.g. Satellite, Bandra West" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Full Location Address *</label>
                        <input type="text" name="location" required value="{{ edit_property.location|default:'' }}" placeholder="Society name, street, landmark" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium">
                    </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Monthly Rent (₹) *</label>
                        <input type="number" name="price" id="prop-price" required step="0.01" value="{{ edit_property.price|default:'' }}" oninput="syncRentDefaults(this.value)" placeholder="18000" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-bold">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Security Deposit (₹) *</label>
                        <input type="number" name="deposit" id="prop-deposit" required step="0.01" value="{{ edit_property.deposit|default:'' }}" placeholder="36000" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-bold">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Brokerage *</label>
                        <input type="text" name="brokerage" id="prop-brokerage" required value="{{ edit_property.brokerage|default:'' }}" placeholder="e.g. 0 / 1 Month" class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-bold">
                    </div>
                </div>

                <div>
                    <label class="text-xs font-bold text-slate-500 uppercase tracking-wide">Description *</label>
                    <textarea name="description" rows="3" required placeholder="Highlight nearby landmarks, society amenities, rules..." class="w-full mt-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 outline-none focus:border-blue-500 text-sm font-medium resize-none">{{ edit_property.description|default:'' }}</textarea>
                </div>
            </section>

            <!-- STEP 3: AMENITIES & SPECIFICATIONS -->
            <section class="bg-white dark:bg-slate-900 rounded-[2rem] p-6 md:p-8 border border-slate-100 dark:border-slate-800 shadow-sm space-y-6">
                <div class="flex items-center gap-3">
                    <span class="w-7 h-7 rounded-full bg-blue-600 text-white text-xs font-extrabold flex items-center justify-center">3</span>
                    <div>
                        <h2 class="text-base font-extrabold">Amenities & Specifications</h2>
                        <p class="text-xs text-slate-500 dark:text-slate-400">Floor info, parking availability & included items</p>
                    </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div class="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 grid grid-cols-2 gap-3">
                        <div>
                            <label class="text-[11px] font-bold text-slate-500 uppercase block mb-1">Total Floors</label>
                            <input type="text" name="total_floors" value="{{ edit_property.total_floors|default:'' }}" placeholder="e.g. 10" class="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-bold outline-none focus:border-blue-500">
                        </div>
                        <div>
                            <label class="text-[11px] font-bold text-slate-500 uppercase block mb-1">Your Floor</label>
                            <input type="text" name="property_floor" value="{{ edit_property.property_floor|default:'' }}" placeholder="e.g. 4th" class="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-bold outline-none focus:border-blue-500">
                        </div>
                    </div>

                    <!-- Parking Space Yes / No -->
                    <div class="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800">
                        <label class="text-[11px] font-bold text-slate-500 uppercase block mb-2">Parking Space</label>
                        <input type="hidden" name="has_parking" id="has-parking" value="{% if edit_property and edit_property.parking_type != 'NONE' %}YES{% else %}NO{% endif %}">
                        <input type="hidden" name="parking_type" id="parking-type-val" value="{{ edit_property.parking_type|default:'NONE' }}">

                        <div class="grid grid-cols-2 gap-2.5">
                            <button type="button" onclick="setParkingYesNo('YES')" id="park-yes-btn" class="py-2.5 rounded-xl border-2 border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center justify-center gap-2 transition-all">
                                <i class="fa-solid fa-square-parking text-emerald-500"></i> Yes
                            </button>
                            <button type="button" onclick="setParkingYesNo('NO')" id="park-no-btn" class="py-2.5 rounded-xl border-2 border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center justify-center gap-2 transition-all">
                                <i class="fa-solid fa-ban text-slate-400"></i> No
                            </button>
                        </div>

                        <div id="parking-subtype-box" class="hidden mt-2.5 pt-2.5 border-t border-slate-200/70 dark:border-slate-700 flex flex-wrap gap-1.5">
                            <button type="button" onclick="setParkingSubtype('BOTH', this)" data-psub="BOTH" class="psub-btn px-2.5 py-1 rounded-lg text-[11px] font-bold border border-slate-200 dark:border-slate-700">Both</button>
                            <button type="button" onclick="setParkingSubtype('TWO_WHEELER', this)" data-psub="TWO_WHEELER" class="psub-btn px-2.5 py-1 rounded-lg text-[11px] font-bold border border-slate-200 dark:border-slate-700">2 Wheeler</button>
                            <button type="button" onclick="setParkingSubtype('FOUR_WHEELER', this)" data-psub="FOUR_WHEELER" class="psub-btn px-2.5 py-1 rounded-lg text-[11px] font-bold border border-slate-200 dark:border-slate-700">4 Wheeler</button>
                        </div>
                    </div>
                </div>

                <!-- Interactive Appliance Steppers -->
                <div>
                    <label class="text-xs font-bold text-slate-500 uppercase tracking-wide mb-3 block">Furnishing & Appliances Count</label>
                    <div class="grid grid-cols-2 sm:grid-cols-5 gap-3">
                        <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 flex flex-col items-center">
                            <i class="fa-solid fa-wind text-cyan-500 text-base mb-1"></i>
                            <span class="text-xs font-bold mb-2">AC Units</span>
                            <div class="flex items-center gap-2">
                                <button type="button" onclick="stepCount('ac_count', -1)" class="w-7 h-7 rounded-lg bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 font-bold text-sm">-</button>
                                <input type="number" readonly name="ac_count" id="ac_count" value="{{ edit_property.ac_count|default:'0' }}" class="w-8 text-center bg-transparent font-extrabold text-sm outline-none">
                                <button type="button" onclick="stepCount('ac_count', 1)" class="w-7 h-7 rounded-lg bg-blue-600 text-white font-bold text-sm">+</button>
                            </div>
                        </div>

                        <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 flex flex-col items-center">
                            <i class="fa-solid fa-bed text-rose-500 text-base mb-1"></i>
                            <span class="text-xs font-bold mb-2">Beds</span>
                            <div class="flex items-center gap-2">
                                <button type="button" onclick="stepCount('bed_count', -1)" class="w-7 h-7 rounded-lg bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 font-bold text-sm">-</button>
                                <input type="number" readonly name="bed_count" id="bed_count" value="{{ edit_property.bed_count|default:'0' }}" class="w-8 text-center bg-transparent font-extrabold text-sm outline-none">
                                <button type="button" onclick="stepCount('bed_count', 1)" class="w-7 h-7 rounded-lg bg-blue-600 text-white font-bold text-sm">+</button>
                            </div>
                        </div>

                        <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 flex flex-col items-center">
                            <i class="fa-solid fa-couch text-orange-500 text-base mb-1"></i>
                            <span class="text-xs font-bold mb-2">Sofa Seats</span>
                            <div class="flex items-center gap-2">
                                <button type="button" onclick="stepCount('sofa_count', -1)" class="w-7 h-7 rounded-lg bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 font-bold text-sm">-</button>
                                <input type="number" readonly name="sofa_count" id="sofa_count" value="{{ edit_property.sofa_count|default:'0' }}" class="w-8 text-center bg-transparent font-extrabold text-sm outline-none">
                                <button type="button" onclick="stepCount('sofa_count', 1)" class="w-7 h-7 rounded-lg bg-blue-600 text-white font-bold text-sm">+</button>
                            </div>
                        </div>

                        <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 flex flex-col items-center">
                            <i class="fa-solid fa-door-closed text-amber-600 text-base mb-1"></i>
                            <span class="text-xs font-bold mb-2">Wardrobes</span>
                            <div class="flex items-center gap-2">
                                <button type="button" onclick="stepCount('wardrobe_count', -1)" class="w-7 h-7 rounded-lg bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 font-bold text-sm">-</button>
                                <input type="number" readonly name="wardrobe_count" id="wardrobe_count" value="{{ edit_property.wardrobe_count|default:'0' }}" class="w-8 text-center bg-transparent font-extrabold text-sm outline-none">
                                <button type="button" onclick="stepCount('wardrobe_count', 1)" class="w-7 h-7 rounded-lg bg-blue-600 text-white font-bold text-sm">+</button>
                            </div>
                        </div>

                        <div class="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 flex flex-col items-center col-span-2 sm:col-span-1">
                            <i class="fa-solid fa-temperature-three-quarters text-red-500 text-base mb-1"></i>
                            <span class="text-xs font-bold mb-2">Geysers</span>
                            <div class="flex items-center gap-2">
                                <button type="button" onclick="stepCount('geyser_count', -1)" class="w-7 h-7 rounded-lg bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 font-bold text-sm">-</button>
                                <input type="number" readonly name="geyser_count" id="geyser_count" value="{{ edit_property.geyser_count|default:'0' }}" class="w-8 text-center bg-transparent font-extrabold text-sm outline-none">
                                <button type="button" onclick="stepCount('geyser_count', 1)" class="w-7 h-7 rounded-lg bg-blue-600 text-white font-bold text-sm">+</button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Other Amenities Pill Cards -->
                <div>
                    <label class="text-xs font-bold text-slate-500 uppercase tracking-wide mb-3 block">Other Amenities</label>
                    <div class="grid grid-cols-2 sm:grid-cols-3 gap-3">
                        <label class="amenity-card cursor-pointer">
                            <input type="checkbox" name="has_lift" class="hidden" {% if edit_property.has_lift %}checked{% endif %}>
                            <div class="p-3.5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 flex items-center gap-3 transition-all">
                                <i class="fa-solid fa-elevator text-lg"></i>
                                <span class="text-xs font-bold">Elevator / Lift</span>
                            </div>
                        </label>
                        <label class="amenity-card cursor-pointer">
                            <input type="checkbox" name="has_modular_kitchen" class="hidden" {% if edit_property.has_modular_kitchen %}checked{% endif %}>
                            <div class="p-3.5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 flex items-center gap-3 transition-all">
                                <i class="fa-solid fa-kitchen-set text-lg"></i>
                                <span class="text-xs font-bold">Modular Kitchen</span>
                            </div>
                        </label>
                        <label class="amenity-card cursor-pointer">
                            <input type="checkbox" name="has_fridge" class="hidden" {% if edit_property.has_fridge %}checked{% endif %}>
                            <div class="p-3.5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 flex items-center gap-3 transition-all">
                                <i class="fa-solid fa-snowflake text-lg"></i>
                                <span class="text-xs font-bold">Refrigerator</span>
                            </div>
                        </label>
                        <label class="amenity-card cursor-pointer">
                            <input type="checkbox" name="has_tv" class="hidden" {% if edit_property.has_tv %}checked{% endif %}>
                            <div class="p-3.5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 flex items-center gap-3 transition-all">
                                <i class="fa-solid fa-tv text-lg"></i>
                                <span class="text-xs font-bold">Television</span>
                            </div>
                        </label>
                        <label class="amenity-card cursor-pointer">
                            <input type="checkbox" name="has_washing_machine" class="hidden" {% if edit_property.has_washing_machine %}checked{% endif %}>
                            <div class="p-3.5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 flex items-center gap-3 transition-all">
                                <i class="fa-solid fa-soap text-lg"></i>
                                <span class="text-xs font-bold">Washing Machine</span>
                            </div>
                        </label>
                        <label class="amenity-card cursor-pointer">
                            <input type="checkbox" name="has_wifi" class="hidden" {% if edit_property.has_wifi %}checked{% endif %}>
                            <div class="p-3.5 rounded-2xl border-2 border-slate-200 dark:border-slate-700 flex items-center gap-3 transition-all">
                                <i class="fa-solid fa-wifi text-lg"></i>
                                <span class="text-xs font-bold">Wi-Fi Internet</span>
                            </div>
                        </label>
                    </div>
                </div>
            </section>

            <!-- STEP 4: MEDIA UPLOAD -->
            <section class="bg-white dark:bg-slate-900 rounded-[2rem] p-6 md:p-8 border border-slate-100 dark:border-slate-800 shadow-sm space-y-4">
                <div class="flex items-center gap-3">
                    <span class="w-7 h-7 rounded-full bg-blue-600 text-white text-xs font-extrabold flex items-center justify-center">4</span>
                    <div>
                        <h2 class="text-base font-extrabold">Photos & Videos</h2>
                        <p class="text-xs text-slate-500 dark:text-slate-400">Upload property photos or walkthrough videos</p>
                    </div>
                </div>

                <label for="file-input" class="block border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-2xl p-6 text-center hover:border-blue-500 hover:bg-blue-50/40 dark:hover:bg-blue-900/10 cursor-pointer transition-all">
                    <input type="file" name="files" id="file-input" multiple accept="image/*,video/*" class="hidden">
                    <i class="fa-solid fa-cloud-arrow-up text-blue-600 text-2xl mb-2"></i>
                    <p class="text-sm font-bold">Tap to select photos & videos</p>
                    <p class="text-[11px] text-slate-400 mt-0.5">Tap the star icon to mark cover image</p>
                </label>

                {% if edit_property and edit_property.media.exists %}
                <div class="space-y-2">
                    <p class="text-xs font-bold text-slate-400 uppercase">Existing Media</p>
                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        {% for m in edit_property.media.all %}
                        <div class="relative rounded-xl overflow-hidden border border-slate-200 dark:border-slate-700 aspect-square bg-slate-100 dark:bg-slate-800" id="existing-media-{{ m.id }}">
                            {% if m.media_type == 'IMAGE' %}
                                <img src="{{ m.file.url }}" class="w-full h-full object-cover">
                            {% else %}
                                <div class="w-full h-full flex items-center justify-center bg-slate-900 text-white"><i class="fa-solid fa-play"></i></div>
                            {% endif %}
                            <button type="button" onclick="deleteExistingMedia({{ m.id }})" class="absolute top-2 right-2 w-7 h-7 rounded-full bg-rose-600 text-white text-xs flex items-center justify-center shadow">
                                <i class="fa-solid fa-trash-can"></i>
                            </button>
                            {% if m.is_poster %}
                            <span class="absolute bottom-2 left-2 px-2 py-0.5 rounded bg-blue-600 text-white text-[9px] font-bold">Cover</span>
                            {% endif %}
                        </div>
                        {% endfor %}
                    </div>
                </div>
                {% endif %}

                <div id="new-media-preview" class="grid grid-cols-2 sm:grid-cols-4 gap-3"></div>
            </section>

            <div class="flex gap-3">
                <a href="{% url 'owner_index' %}" class="flex-1 text-center py-4 rounded-2xl bg-slate-200 dark:bg-slate-800 font-bold text-sm text-slate-700 dark:text-slate-200">Cancel</a>
                <button type="submit" id="submit-prop-btn" class="flex-[2] py-4 rounded-2xl bg-blue-600 hover:bg-blue-700 text-white font-extrabold text-sm shadow-xl shadow-blue-500/25 transition-transform active:scale-95">
                    {% if edit_property %}Update Property{% else %}Publish Property{% endif %}
                </button>
            </div>
        </form>
    </main>

    <script>
        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
        let selectedFiles = [];
        let depositTouched = {{ edit_property|yesno:"true,false" }};
        let brokerageTouched = {{ edit_property|yesno:"true,false" }};

        const TENANT_LABELS = {
            'ALL': 'Any (Family & Bachelors)',
            'FAMILY': 'Family Only',
            'BACHELORS': 'Bachelors (Boys & Girls)',
            'BACHELOR_BOYS': 'Bachelor Boys Only',
            'BACHELOR_GIRLS': 'Bachelor Girls Only',
            'FAMILY_GIRLS': 'Family & Bachelor Girls',
            'FAMILY_BOYS': 'Family & Bachelor Boys'
        };

        document.getElementById('prop-deposit').addEventListener('input', () => depositTouched = true);
        document.getElementById('prop-brokerage').addEventListener('input', () => brokerageTouched = true);

        function toggleTheme() {
            document.documentElement.classList.toggle('dark');
            localStorage.theme = document.documentElement.classList.contains('dark') ? 'dark' : 'light';
        }

        function showToast(msg, isError = false) {
            const toast = document.getElementById('form-toast');
            const icon = document.getElementById('toast-icon');
            document.getElementById('toast-msg').innerText = msg;
            icon.className = isError ? 'fa-solid fa-circle-exclamation text-rose-500' : 'fa-solid fa-circle-check text-emerald-500';
            toast.classList.remove('translate-y-10', 'opacity-0');
            setTimeout(() => toast.classList.add('translate-y-10', 'opacity-0'), 3000);
        }

        function selectRole(role, btn) {
            document.getElementById('poster-role').value = role;
            document.querySelectorAll('.role-card').forEach(c => c.classList.remove('role-card-active'));
            if (btn) btn.classList.add('role-card-active');
            if (!brokerageTouched) {
                const rentVal = document.getElementById('prop-price').value;
                document.getElementById('prop-brokerage').value = role === 'OWNER' ? '0' : (rentVal || '1 Month');
            }
        }

        function selectBuildingType(val, btn) {
            document.getElementById('building-type').value = val;
            document.querySelectorAll('.btype-btn').forEach(b => b.classList.remove('pill-active'));
            if (btn) btn.classList.add('pill-active');
        }

        function selectFurnish(val, btn) {
            document.getElementById('furnish-type').value = val;
            document.querySelectorAll('.furnish-btn').forEach(b => b.classList.remove('pill-active'));
            if (btn) btn.classList.add('pill-active');
        }

        function toggleTenantDropdown() {
            document.getElementById('tenant-dropdown-panel').classList.toggle('hidden');
            document.getElementById('tenant-dropdown-chevron').classList.toggle('rotate-180');
        }

        function selectTenantOption(val, label) {
            document.getElementById('targeted-tenant').value = val;
            document.getElementById('tenant-dropdown-label').innerText = label;
            document.getElementById('tenant-dropdown-panel').classList.add('hidden');
            document.getElementById('tenant-dropdown-chevron').classList.remove('rotate-180');
        }

        function syncRentDefaults(val) {
            if (!depositTouched) document.getElementById('prop-deposit').value = val;
            if (!brokerageTouched) {
                const role = document.getElementById('poster-role').value;
                document.getElementById('prop-brokerage').value = role === 'OWNER' ? '0' : val;
            }
        }

        function setParkingYesNo(choice) {
            document.getElementById('has-parking').value = choice;
            const yesBtn = document.getElementById('park-yes-btn');
            const noBtn = document.getElementById('park-no-btn');
            const subBox = document.getElementById('parking-subtype-box');

            yesBtn.classList.remove('pill-active');
            noBtn.classList.remove('pill-active');

            if (choice === 'YES') {
                yesBtn.classList.add('pill-active');
                subBox.classList.remove('hidden');
                const currentSub = document.getElementById('parking-type-val').value;
                const nextSub = (currentSub && currentSub !== 'NONE') ? currentSub : 'BOTH';
                setParkingSubtype(nextSub, document.querySelector(`.psub-btn[data-psub="${nextSub}"]`));
            } else {
                noBtn.classList.add('pill-active');
                subBox.classList.add('hidden');
                document.getElementById('parking-type-val').value = 'NONE';
            }
        }

        function setParkingSubtype(val, btn) {
            document.getElementById('parking-type-val').value = val;
            document.querySelectorAll('.psub-btn').forEach(b => b.classList.remove('pill-active'));
            if (btn) btn.classList.add('pill-active');
        }

        function stepCount(id, delta) {
            const inp = document.getElementById(id);
            const next = Math.max(0, (parseInt(inp.value) || 0) + delta);
            inp.value = next;
        }

        // Media previews
        document.getElementById('file-input').addEventListener('change', (e) => {
            selectedFiles = Array.from(e.target.files).map((f, idx) => ({
                index: idx,
                name: f.name,
                isImage: f.type.startsWith('image/'),
                url: f.type.startsWith('image/') ? URL.createObjectURL(f) : null
            }));
            document.getElementById('poster-index').value = '0';
            renderNewMedia();
        });

        function setPoster(idx) {
            document.getElementById('poster-index').value = idx;
            renderNewMedia();
        }

        function renderNewMedia() {
            const box = document.getElementById('new-media-preview');
            const posterIdx = parseInt(document.getElementById('poster-index').value) || 0;
            box.innerHTML = selectedFiles.map(f => {
                const isCover = f.index === posterIdx;
                return `
                    <div class="relative rounded-xl overflow-hidden border-2 ${isCover ? 'border-blue-600' : 'border-slate-200 dark:border-slate-700'} aspect-square bg-slate-100 dark:bg-slate-800">
                        ${f.isImage ? `<img src="${f.url}" class="w-full h-full object-cover">` : `<div class="w-full h-full flex flex-col items-center justify-center bg-slate-900 text-white p-2 text-center"><i class="fa-solid fa-video mb-1"></i><span class="text-[10px] truncate w-full">${f.name}</span></div>`}
                        <button type="button" onclick="setPoster(${f.index})" class="absolute top-2 right-2 w-7 h-7 rounded-full ${isCover ? 'bg-blue-600 text-white' : 'bg-black/40 text-white/80'} text-xs flex items-center justify-center shadow" title="Set Cover">
                            <i class="fa-solid fa-star"></i>
                        </button>
                        ${isCover ? `<span class="absolute bottom-2 left-2 px-2 py-0.5 rounded bg-blue-600 text-white text-[9px] font-bold">Cover</span>` : ''}
                    </div>`;
            }).join('');
        }

        async function deleteExistingMedia(mediaId) {
            try {
                const res = await fetch(`/owner/media/delete/${mediaId}/`, {
                    method: 'POST',
                    headers: { 'X-CSRFToken': csrfToken }
                });
                const data = await res.json();
                if (data.status === 'success') {
                    const el = document.getElementById(`existing-media-${mediaId}`);
                    if (el) el.remove();
                    showToast("Media removed.");
                }
            } catch (err) {
                showToast("Failed to delete media.", true);
            }
        }

        async function submitOwnerProperty(e) {
            e.preventDefault();
            const role = document.getElementById('poster-role').value;
            if (!role) {
                showToast("Please select whether you are an Owner or Agent first.", true);
                document.getElementById('role-section').scrollIntoView({ behavior: 'smooth', block: 'center' });
                return;
            }

            const btn = document.getElementById('submit-prop-btn');
            btn.disabled = true;
            btn.innerText = "Saving...";

            try {
                const res = await fetch('{% url "owner_save_property" %}', {
                    method: 'POST',
                    headers: { 'X-CSRFToken': csrfToken },
                    body: new FormData(e.target)
                });
                const data = await res.json();
                if (data.status === 'success') {
                    showToast("Property saved successfully!");
                    setTimeout(() => window.location.href = '{% url "owner_index" %}', 800);
                } else {
                    showToast(data.error || "Could not save property.", true);
                    btn.disabled = false;
                    btn.innerText = "{% if edit_property %}Update Property{% else %}Publish Property{% endif %}";
                }
            } catch (err) {
                showToast("Network error while saving.", true);
                btn.disabled = false;
                btn.innerText = "{% if edit_property %}Update Property{% else %}Publish Property{% endif %}";
            }
        }

        window.addEventListener('DOMContentLoaded', () => {
            const initRole = document.getElementById('poster-role').value;
            if (initRole) selectRole(initRole, document.querySelector(`.role-card[data-role-card="${initRole}"]`));

            const initBType = document.getElementById('building-type').value || 'FLAT';
            selectBuildingType(initBType, document.querySelector(`.btype-btn[data-btype="${initBType}"]`));

            const initFurnish = document.getElementById('furnish-type').value || 'SEMI';
            selectFurnish(initFurnish, document.querySelector(`.furnish-btn[data-furnish="${initFurnish}"]`));

            const initTenant = document.getElementById('targeted-tenant').value || 'ALL';
            document.getElementById('tenant-dropdown-label').innerText = TENANT_LABELS[initTenant] || 'Any (Family & Bachelors)';

            const initParking = document.getElementById('has-parking').value || 'NO';
            setParkingYesNo(initParking);
        });
    </script>
</body>
</html>
```

---

### 9. `templates/property_detail.html` *(CSS Load Fix + Building Type Badge + Clean OG Image)*
```html
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <title>VH Rentals | {{ property.property_name }}</title>

    <!-- Open Graph / Twitter Rich Share Cards -->
    <meta property="og:type" content="website">
    <meta property="og:url" content="{{ request.build_absolute_uri }}">
    <meta property="og:title" content="VH Rentals | {{ property.property_name }} - ₹{{ property.price|floatformat:0 }}/month">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:url" content="{{ request.build_absolute_uri }}">
    <meta name="twitter:title" content="VH Rentals | {{ property.property_name }} - ₹{{ property.price|floatformat:0 }}/month">

    {% with first_img=property.media.all|first %}
        {% if first_img and first_img.media_type == 'IMAGE' %}
            <meta property="og:image" content="{{ request.scheme }}://{{ request.get_host }}{{ first_img.file.url }}">
            <meta name="twitter:image" content="{{ request.scheme }}://{{ request.get_host }}{{ first_img.file.url }}">
        {% else %}
            <meta property="og:image" content="https://placehold.co/1200x630/2563eb/ffffff?text=VH+Rentals+Property">
            <meta name="twitter:image" content="https://placehold.co/1200x630/2563eb/ffffff?text=VH+Rentals+Property">
        {% endif %}
    {% endwith %}

    <style>
        html { opacity: 0; transition: opacity 0.2s ease-in-out; }
        html.tw-loaded { opacity: 1; }
    </style>
    <script>
        if (localStorage.theme === 'dark') document.documentElement.classList.add('dark');
        window.tailwind = {
            config: {
                darkMode: 'class',
                theme: { extend: { colors: { primary: '#2563eb', secondary: '#64748b', accent: '#f59e0b', whatsapp: '#25D366' } } }
            }
        };
    </script>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        (function() {
            var revealed = false;
            function reveal() { if (!revealed) { revealed = true; document.documentElement.classList.add('tw-loaded'); } }
            var observer = new MutationObserver(function() {
                var styles = document.head.querySelectorAll('style');
                for (var i = 0; i < styles.length; i++) {
                    if (styles[i].textContent && styles[i].textContent.indexOf('--tw-') !== -1) {
                        observer.disconnect(); requestAnimationFrame(reveal); break;
                    }
                }
            });
            observer.observe(document.head, { childList: true, subtree: true });
            window.addEventListener('load', function() { setTimeout(reveal, 50); });
            setTimeout(reveal, 450);
        })();
    </script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
        body { font-family: 'Inter', sans-serif; }
        .hide-scrollbar::-webkit-scrollbar { display: none; }
        .hide-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
    </style>
</head>
<body class="bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 antialiased pb-24">

    <nav class="fixed top-0 left-0 right-0 z-50 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border-b border-slate-100 dark:border-slate-800">
        <div class="max-w-4xl mx-auto px-4 h-14 flex justify-between items-center">
            <button onclick="handleBack()" class="flex items-center gap-2 text-sm font-semibold text-slate-500 hover:text-slate-900 dark:hover:text-white transition-colors">
                <i class="fa-solid fa-arrow-left"></i>
                <span>Back</span>
            </button>
            <div class="flex items-center gap-4 text-lg">
                <button onclick="toggleFavoriteDetail({{ property.id }}, this)" class="text-rose-500 hover:scale-110 active:scale-95 transition-transform" title="Save to Favorites">
                    <i class="{% if is_favorite %}fa-solid{% else %}fa-regular{% endif %} fa-heart" id="fav-icon"></i>
                </button>
                <a href="tel:9825154001" class="text-blue-600 dark:text-blue-400 p-1 hover:scale-110 active:scale-95 transition-transform">
                    <i class="fa-solid fa-phone"></i>
                </a>
                <button onclick="sharePropertyDetails()" class="text-indigo-600 dark:text-indigo-400 p-1 hover:scale-110 active:scale-95 transition-transform" title="Share Property Details">
                    <i class="fa-solid fa-share-nodes"></i>
                </button>
            </div>
        </div>
    </nav>

    <div id="share-toast" class="fixed bottom-24 left-1/2 -translate-x-1/2 z-50 bg-slate-900/95 dark:bg-white/95 text-white dark:text-slate-900 px-6 py-3 rounded-full shadow-2xl text-xs font-bold tracking-wide flex items-center gap-2.5 transition-all duration-300 transform translate-y-12 opacity-0 pointer-events-none">
        <i class="fa-solid fa-circle-check text-emerald-500 text-sm"></i>
        <span>Copied to Clipboard! Opening WhatsApp...</span>
    </div>

    <main class="pt-20 px-4 max-w-4xl mx-auto space-y-6">

        <!-- Media Gallery -->
        <div class="bg-white dark:bg-slate-900 rounded-[2rem] overflow-hidden border border-slate-100 dark:border-slate-800 shadow-sm">
            <div class="relative w-full max-w-md mx-auto aspect-[3/4] md:aspect-[4/5] bg-black overflow-hidden flex items-center justify-center">
                <div id="media-track" class="absolute inset-0 flex transition-transform duration-500 ease-in-out">
                    {% if property.media.exists %}
                        {% for m in property.media.all %}
                            <div class="w-full h-full flex-shrink-0 flex items-center justify-center bg-black">
                                {% if m.media_type == 'VIDEO' %}
                                    <video class="main-video w-full h-full object-contain" src="{{ m.file.url }}" controls muted playsinline></video>
                                {% else %}
                                    <img class="w-full h-full object-contain" src="{{ m.file.url }}" alt="Property Asset" loading="lazy">
                                {% endif %}
                            </div>
                        {% endfor %}
                    {% else %}
                        <div class="w-full h-full flex items-center justify-center text-center text-slate-400 bg-slate-950">
                            <div>
                                <i class="fa-regular fa-image text-4xl mb-2"></i>
                                <p class="text-xs font-bold uppercase tracking-wider">No Media Loaded</p>
                            </div>
                        </div>
                    {% endif %}
                </div>

                {% if property.media.count > 1 %}
                <button onclick="prevSlide()" class="absolute left-4 top-1/2 -translate-y-1/2 bg-white/80 dark:bg-slate-800/80 hover:bg-white dark:hover:bg-slate-700 w-10 h-10 rounded-full flex items-center justify-center shadow-md text-slate-700 dark:text-slate-200 transition-all z-10">
                    <i class="fa-solid fa-chevron-left"></i>
                </button>
                <button onclick="nextSlide()" class="absolute right-4 top-1/2 -translate-y-1/2 bg-white/80 dark:bg-slate-800/80 hover:bg-white dark:hover:bg-slate-700 w-10 h-10 rounded-full flex items-center justify-center shadow-md text-slate-700 dark:text-slate-200 transition-all z-10">
                    <i class="fa-solid fa-chevron-right"></i>
                </button>
                {% endif %}
            </div>

            {% if property.media.count > 1 %}
            <div id="thumbnail-scroller" class="p-4 border-t border-slate-100 dark:border-slate-800 overflow-x-auto flex gap-3 hide-scrollbar">
                {% for m in property.media.all %}
                <div data-thumbnail-index="{{ forloop.index0 }}" onclick="selectSlide({{ forloop.index0 }})" class="thumbnail-item w-20 h-16 rounded-xl overflow-hidden bg-slate-50 dark:bg-slate-800 flex-shrink-0 cursor-pointer border-2 border-transparent transition-all">
                    {% if m.media_type == 'VIDEO' %}
                        <div class="w-full h-full flex items-center justify-center bg-slate-950 text-white text-xs"><i class="fa-solid fa-play"></i></div>
                    {% else %}
                        <img src="{{ m.file.url }}" class="w-full h-full object-cover" loading="lazy">
                    {% endif %}
                </div>
                {% endfor %}
            </div>
            {% endif %}
        </div>

        <!-- Summary Header -->
        <div class="bg-white dark:bg-slate-900 p-6 md:p-8 rounded-[2rem] border border-slate-100 dark:border-slate-800 shadow-sm space-y-4">
            <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <div class="flex flex-wrap gap-2">
                        <span class="px-3 py-1 bg-blue-50 dark:bg-blue-950/40 text-blue-600 dark:text-blue-400 text-[10px] font-black uppercase tracking-wider rounded-full">
                            {{ property.get_building_type_display }}
                        </span>
                        <span class="px-3 py-1 bg-indigo-50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400 text-[10px] font-black uppercase tracking-wider rounded-full">
                            {{ property.get_type_display }}
                        </span>
                        {% if property.poster_role %}
                        <span class="px-3 py-1 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400 text-[10px] font-black uppercase tracking-wider rounded-full">
                            Posted by {{ property.get_poster_role_display }}
                        </span>
                        {% endif %}
                    </div>
                    <h1 class="text-2xl md:text-3xl font-black mt-2 leading-tight text-slate-800 dark:text-white">{{ property.property_name }}</h1>
                    <p class="text-slate-400 text-xs font-semibold flex items-center gap-1.5 mt-1">
                        <i class="fa-solid fa-location-dot text-blue-500"></i>
                        <span>{{ property.location }}, {{ property.area }}</span>
                    </p>
                </div>
                <div class="bg-blue-50 dark:bg-blue-950/40 px-6 py-4 rounded-3xl shrink-0 flex flex-col items-center md:items-end">
                    <span class="text-[9px] font-black text-slate-400 uppercase tracking-widest leading-none mb-1">Monthly Rent</span>
                    <span class="text-blue-600 dark:text-blue-400 text-2xl font-black leading-none">₹{{ property.price|floatformat:0 }}</span>
                </div>
            </div>

            <div class="grid grid-cols-2 md:grid-cols-3 gap-3 pt-6 border-t border-slate-100 dark:border-slate-800 text-xs">
                <div class="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-2xl flex flex-col">
                    <span class="text-slate-400 font-bold uppercase tracking-wider text-[9px] mb-1">Security Deposit</span>
                    <span class="text-slate-800 dark:text-white font-extrabold text-sm">₹{{ property.deposit|floatformat:0 }}</span>
                </div>
                <div class="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-2xl flex flex-col">
                    <span class="text-slate-400 font-bold uppercase tracking-wider text-[9px] mb-1">Brokerage</span>
                    <span class="text-slate-800 dark:text-white font-extrabold text-sm">{{ property.brokerage }}</span>
                </div>
                <div class="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-2xl flex flex-col col-span-2 md:col-span-1">
                    <span class="text-slate-400 font-bold uppercase tracking-wider text-[9px] mb-1">Tenant Preference</span>
                    <span class="text-indigo-600 dark:text-indigo-400 font-extrabold text-sm">{{ property.get_tenant_label }}</span>
                </div>
            </div>
        </div>

        <!-- Description -->
        <div class="bg-white dark:bg-slate-900 p-6 md:p-8 rounded-[2rem] border border-slate-100 dark:border-slate-800 shadow-sm space-y-3">
            <h3 class="text-sm font-black uppercase tracking-widest text-slate-400">Description</h3>
            <p class="text-sm leading-relaxed text-slate-600 dark:text-slate-300 whitespace-pre-line">{{ property.description }}</p>
        </div>

        <!-- Amenities -->
        <div class="bg-white dark:bg-slate-900 p-6 md:p-8 rounded-[2rem] border border-slate-100 dark:border-slate-800 shadow-sm space-y-4">
            <h3 class="text-sm font-black uppercase tracking-widest text-slate-400 mb-6">Amenity Specifications</h3>
            <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
                {% if property.property_floor %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-stairs"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Floor</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">{{ property.property_floor }} / {{ property.total_floors|default:"Total" }}</span>
                    </div>
                </div>
                {% endif %}

                {% if property.has_lift %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-elevator"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Lift</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">Yes, Available</span>
                    </div>
                </div>
                {% endif %}

                {% if property.parking_type != 'NONE' %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-emerald-100 dark:bg-emerald-900/30 text-emerald-600 dark:text-emerald-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-square-p"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Parking Space</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">{{ property.get_parking_type_display }}</span>
                    </div>
                </div>
                {% endif %}

                {% if property.has_modular_kitchen %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-amber-100 dark:bg-amber-900/30 text-amber-600 dark:text-amber-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-kitchen-set"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Kitchen</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">Modular Style</span>
                    </div>
                </div>
                {% endif %}

                {% if property.ac_count > 0 %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-cyan-100 dark:bg-cyan-900/30 text-cyan-600 dark:text-cyan-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-wind"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Air Conditioner</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">{{ property.ac_count }} Units Fitted</span>
                    </div>
                </div>
                {% endif %}

                {% if property.bed_count > 0 %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-rose-100 dark:bg-rose-900/30 text-rose-600 dark:text-rose-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-bed"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Beds</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">{{ property.bed_count }} Beds Provided</span>
                    </div>
                </div>
                {% endif %}

                {% if property.sofa_count > 0 %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-couch"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Living Sofa</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">{{ property.sofa_count }} Seater Sofa</span>
                    </div>
                </div>
                {% endif %}

                {% if property.wardrobe_count > 0 %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-door-closed"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Wardrobes</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">{{ property.wardrobe_count }} Fitted Cabinets</span>
                    </div>
                </div>
                {% endif %}

                {% if property.geyser_count > 0 %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-temperature-three-quarters"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Hot Water</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">{{ property.geyser_count }} Geysers Installed</span>
                    </div>
                </div>
                {% endif %}

                {% if property.has_fridge %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-sky-100 dark:bg-sky-900/30 text-sky-600 dark:text-sky-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-snowflake"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Refrigerator</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">Refrigerator Included</span>
                    </div>
                </div>
                {% endif %}

                {% if property.has_washing_machine %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-teal-100 dark:bg-teal-900/30 text-teal-600 dark:text-teal-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-soap"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Laundry</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">Washing Machine</span>
                    </div>
                </div>
                {% endif %}

                {% if property.has_tv %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-violet-100 dark:bg-violet-900/30 text-violet-600 dark:text-violet-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-tv"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Entertainment</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">TV Set Included</span>
                    </div>
                </div>
                {% endif %}

                {% if property.has_wifi %}
                <div class="flex items-center gap-4 p-4 bg-slate-50/50 dark:bg-slate-800/30 rounded-2xl border border-slate-100 dark:border-slate-800">
                    <div class="w-12 h-12 bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400 rounded-xl flex items-center justify-center text-lg flex-shrink-0"><i class="fa-solid fa-wifi"></i></div>
                    <div class="flex flex-col min-w-0">
                        <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider leading-none mb-1">Broadband</span>
                        <span class="text-sm font-bold text-slate-800 dark:text-white truncate">Wi-Fi Installed</span>
                    </div>
                </div>
                {% endif %}
            </div>
        </div>
    </main>

    <!-- Bottom Sticky Action Bar -->
    <div class="fixed bottom-0 left-0 right-0 bg-white dark:bg-slate-900 border-t border-slate-100 dark:border-slate-800 z-50 py-4 px-6 shadow-[0_-4px_24px_rgba(0,0,0,0.05)]">
        <div class="max-w-4xl mx-auto flex items-center gap-4">
            <a href="tel:9825154001" class="flex-1 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-slate-800 dark:text-white text-center py-4 rounded-2xl font-bold transition-all flex items-center justify-center gap-2">
                <i class="fa-solid fa-phone"></i><span>Direct Call</span>
            </a>
            <a id="bottom-whatsapp" href="#" target="_blank" class="flex-1 bg-whatsapp text-white text-center py-4 rounded-2xl font-bold hover:opacity-90 transition-all flex items-center justify-center gap-2">
                <i class="fa-brands fa-whatsapp text-lg"></i><span>WhatsApp Support</span>
            </a>
        </div>
    </div>

    <script>
        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

        async function toggleFavoriteDetail(propId) {
            const icon = document.getElementById('fav-icon');
            try {
                const res = await fetch('/api/favorite/toggle/', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken},
                    body: JSON.stringify({property_id: propId})
                });
                const data = await res.json();
                if (data.status === 'added') { icon.classList.remove('fa-regular'); icon.classList.add('fa-solid'); }
                else if (data.status === 'removed') { icon.classList.remove('fa-solid'); icon.classList.add('fa-regular'); }
            } catch (e) {}
        }

        const mediaItems = [
            {% if property.media.exists %}{% for m in property.media.all %}{ url: "{{ m.file.url }}", type: "{{ m.media_type }}" },{% endfor %}{% endif %}
        ];
        let currentSlideIndex = 0;
        let slideTimer = null;

        function showSlide(index) {
            index = parseInt(index);
            if (isNaN(index) || mediaItems.length === 0) return;
            if (index >= mediaItems.length) currentSlideIndex = 0;
            else if (index < 0) currentSlideIndex = mediaItems.length - 1;
            else currentSlideIndex = index;

            document.getElementById('media-track').style.transform = `translateX(-${currentSlideIndex * 100}%)`;
            document.querySelectorAll('.main-video').forEach((video, idx) => {
                video.pause();
                if (idx === currentSlideIndex) { video.currentTime = 0; video.play().catch(() => {}); }
            });
            document.querySelectorAll('.thumbnail-item').forEach((thumb) => {
                const thumbIdx = parseInt(thumb.getAttribute('data-thumbnail-index'));
                thumb.classList.toggle('border-blue-500', thumbIdx === currentSlideIndex);
                thumb.classList.toggle('border-transparent', thumbIdx !== currentSlideIndex);
            });
        }

        function nextSlide() { showSlide(currentSlideIndex + 1); resetSlideshowTimer(); }
        function prevSlide() { showSlide(currentSlideIndex - 1); resetSlideshowTimer(); }
        function selectSlide(index) { showSlide(index); resetSlideshowTimer(); }

        function startSlideshowTimer() {
            slideTimer = setInterval(() => {
                const activeVideo = document.querySelectorAll('.main-video')[currentSlideIndex];
                if (activeVideo && !activeVideo.paused) return;
                showSlide(currentSlideIndex + 1);
            }, 4000);
        }

        function resetSlideshowTimer() { if (slideTimer) clearInterval(slideTimer); startSlideshowTimer(); }

        let touchStartX = 0;
        const trackContainer = document.getElementById('media-track');
        trackContainer.addEventListener('touchstart', e => touchStartX = e.changedTouches[0].screenX, { passive: true });
        trackContainer.addEventListener('touchend', e => {
            const diff = e.changedTouches[0].screenX - touchStartX;
            if (diff < -50) nextSlide();
            else if (diff > 50) prevSlide();
        }, { passive: true });

        function getFormattedShareMessage() {
            const title = "{{ property.property_name|escapejs }}";
            const tenant = "{{ property.get_tenant_label|escapejs }}";
            const price = "₹{{ property.price|floatformat:0 }}";
            const url = window.location.href;
            let amenities = [];
            {% if property.property_floor %}amenities.push("🏢 *Floor:* {{ property.property_floor }} / {{ property.total_floors|default:'Total' }}");{% endif %}
            {% if property.has_lift %}amenities.push("🛗 *Lift:* Available");{% endif %}
            {% if property.parking_type != 'NONE' %}amenities.push("🅿️ *Parking:* {{ property.get_parking_type_display }}");{% endif %}
            {% if property.has_modular_kitchen %}amenities.push("🍳 *Kitchen:* Modular Style");{% endif %}
            {% if property.ac_count > 0 %}amenities.push("❄️ *AC:* {{ property.ac_count }} Units Fitted");{% endif %}
            {% if property.bed_count > 0 %}amenities.push("🛏️ *Beds:* {{ property.bed_count }} Beds Provided");{% endif %}
            {% if property.sofa_count > 0 %}amenities.push("🛋️ *Sofa:* {{ property.sofa_count }} Seater");{% endif %}
            {% if property.wardrobe_count > 0 %}amenities.push("🚪 *Wardrobes:* {{ property.wardrobe_count }}");{% endif %}
            {% if property.geyser_count > 0 %}amenities.push("🚿 *Geysers:* {{ property.geyser_count }}");{% endif %}
            {% if property.has_fridge %}amenities.push("🧊 *Refrigerator:* Included");{% endif %}
            {% if property.has_washing_machine %}amenities.push("🧼 *Laundry:* Washing Machine");{% endif %}
            {% if property.has_tv %}amenities.push("📺 *TV:* Included");{% endif %}
            {% if property.has_wifi %}amenities.push("📶 *Wi-Fi:* Installed");{% endif %}

            return `*🏠 ${title}*\n\n*👥 Tenant Type:* ${tenant}\n*💰 Rent / per month:* ${price}\n\n*✨ Amenities:*\n${amenities.map(i => `• ${i}`).join("\n")}\n\n*📞 Contact:* 9825154001\n\n${url}`;
        }

        function sharePropertyDetails() {
            const shareText = getFormattedShareMessage();
            if (navigator.share) {
                navigator.share({ title: "VH Rentals | {{ property.property_name|escapejs }}", text: shareText }).catch(() => triggerFallbackClipboardShare(shareText));
            } else {
                triggerFallbackClipboardShare(shareText);
            }
        }

        function triggerFallbackClipboardShare(text) {
            navigator.clipboard?.writeText(text).catch(() => {});
            const toast = document.getElementById("share-toast");
            toast.classList.remove("translate-y-12", "opacity-0");
            setTimeout(() => toast.classList.add("translate-y-12", "opacity-0"), 3000);
            setTimeout(() => window.open(`https://api.whatsapp.com/send?text=${encodeURIComponent(text)}`, '_blank'), 800);
        }

        document.addEventListener('DOMContentLoaded', () => {
            {% for m in property.media.all %}{% if m.is_poster %}currentSlideIndex = {{ forloop.index0 }};{% endif %}{% endfor %}
            showSlide(currentSlideIndex);
            startSlideshowTimer();
            const message = `Hello! I'm interested in VH Rentals property: "{{ property.property_name|escapejs }}" in {{ property.area|escapejs }}. Link: ${window.location.href}`;
            document.getElementById('bottom-whatsapp').setAttribute('href', `https://api.whatsapp.com/send?phone=9825154001&text=${encodeURIComponent(message)}`);
        });

        function handleBack() {
            if (document.referrer && document.referrer.includes(window.location.host)) window.history.back();
            else window.location.href = '/';
        }
    </script>
</body>
</html>
```

---

### 10. `templates/dashboard.html` *(Added `building_type` + Fixed Live Poll Stop→Download Button Swap)*
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EliteEstates | Admin Panel</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght=300;400;500;600;700&display=swap');
        body { font-family: 'Inter', sans-serif; background-color: #f1f5f9; }
        .custom-scrollbar::-webkit-scrollbar { width: 6px; }
        .custom-scrollbar::-webkit-scrollbar-track { background: #f1f5f9; }
        .custom-scrollbar::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 10px; }
    </style>
</head>
<body class="text-slate-800">

    <div id="toast-container" class="fixed top-5 right-5 z-[100] flex flex-col gap-3 pointer-events-none"></div>

    <div id="custom-confirm-modal" class="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-[90] hidden flex items-center justify-center p-4">
        <div class="bg-white rounded-3xl p-8 max-w-md w-full border border-slate-100 shadow-2xl transform transition-all duration-300 scale-95 opacity-0" id="confirm-modal-box">
            <div class="w-12 h-12 rounded-2xl bg-rose-50 flex items-center justify-center text-rose-500 text-xl mb-4" id="confirm-icon">
                <i class="fa-solid fa-triangle-exclamation"></i>
            </div>
            <h3 class="text-lg font-bold text-slate-800" id="confirm-title">Confirm Action</h3>
            <p class="text-slate-500 text-sm mt-2" id="confirm-message">Are you sure you want to proceed with this task?</p>
            <div class="flex items-center gap-3 mt-6">
                <button id="confirm-cancel-btn" class="flex-1 bg-slate-100 text-slate-600 font-semibold py-3 rounded-xl hover:bg-slate-200 transition-colors">Cancel</button>
                <button id="confirm-action-btn" class="flex-1 bg-rose-600 text-white font-semibold py-3 rounded-xl hover:bg-rose-700 transition-colors shadow-lg shadow-rose-100">Confirm</button>
            </div>
        </div>
    </div>

    <div class="flex min-h-screen">
        <aside class="w-64 bg-slate-900 text-white flex-shrink-0 hidden lg:flex flex-col">
            <div class="p-6 flex items-center gap-3">
                <div class="bg-indigo-500 p-2 rounded-lg"><i class="fa-solid fa-house-lock text-white"></i></div>
                <span class="text-xl font-bold tracking-tight">AdminPortal</span>
            </div>
            <nav class="mt-2 flex-1 px-4 space-y-2">
                <a href="{% url 'admin_dashboard' %}" class="flex items-center gap-3 bg-indigo-600 text-white px-4 py-3 rounded-xl transition-all"><i class="fa-solid fa-layer-group"></i><span>Properties</span></a>
                <a href="{% url 'customer_dashboard' %}" class="flex items-center gap-3 text-slate-300 hover:bg-slate-800 px-4 py-3 rounded-xl transition-all"><i class="fa-solid fa-users"></i><span>Customers</span></a>
                <a href="{% url 'owner_dashboard' %}" class="flex items-center gap-3 text-slate-300 hover:bg-slate-800 px-4 py-3 rounded-xl transition-all"><i class="fa-solid fa-user-tie"></i><span>Owners</span></a>
            </nav>
            <div class="p-4 border-t border-slate-800">
                <div class="flex items-center gap-3 px-4 py-3">
                    <div class="w-10 h-10 rounded-full bg-slate-700 border border-slate-600"></div>
                    <div>
                        <p class="text-sm font-bold">Admin User</p>
                        <p class="text-xs text-slate-500">Super Admin</p>
                    </div>
                </div>
            </div>
        </aside>

        <main class="flex-1 flex flex-col min-w-0 overflow-hidden">
            <header class="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-8 flex-shrink-0">
                <h1 id="page-title" class="text-xl font-bold text-slate-800">Property Listings</h1>
                <div class="flex items-center gap-4">
                    <button onclick="showAddView()" class="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-semibold hover:bg-indigo-700 flex items-center gap-2 shadow-md shadow-indigo-100">
                        <i class="fa-solid fa-plus"></i><span>Add Property</span>
                    </button>
                </div>
            </header>

            <div id="main-content-scroll" class="flex-1 overflow-y-auto p-8 custom-scrollbar">
                <div id="list-view" class="space-y-6">
                    <div class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
                        <table class="w-full text-left border-collapse">
                            <thead>
                                <tr class="bg-slate-50 border-b border-slate-200">
                                    <th class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Property</th>
                                    <th class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Type</th>
                                    <th class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Area (Locality)</th>
                                    <th class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Price/Deposit</th>
                                    <th class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Media & Reel Status</th>
                                    <th class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-slate-100" id="property-table-body">
                                {% for property in properties %}
                                <tr class="hover:bg-slate-50/50 transition-colors" data-property-id="{{ property.id }}">
                                    <td class="px-6 py-4">
                                        <div class="flex items-center gap-4">
                                            <div class="w-14 h-14 rounded-xl overflow-hidden bg-slate-100 border border-slate-200 flex-shrink-0">
                                                {% for media in property.media.all %}
                                                    {% if media.is_poster %}
                                                        <img src="{{ media.file.url }}" class="w-full h-full object-cover">
                                                    {% endif %}
                                                {% empty %}
                                                    <div class="w-full h-full flex items-center justify-center bg-slate-200"><i class="fa-solid fa-image text-slate-400"></i></div>
                                                {% endfor %}
                                            </div>
                                            <div>
                                                <p class="font-bold text-slate-800">{{ property.property_name }}</p>
                                                <p class="text-xs text-slate-400 truncate max-w-xs">{{ property.get_building_type_display }} • {{ property.get_tenant_label }}</p>
                                            </div>
                                        </div>
                                    </td>
                                    <td class="px-6 py-4">
                                        <span class="px-3 py-1 rounded-full text-[10px] font-bold uppercase {% if property.type == 'FULL' %}bg-indigo-100 text-indigo-700{% elif property.type == 'SEMI' %}bg-amber-100 text-amber-700{% else %}bg-slate-100 text-slate-700{% endif %}">
                                            {{ property.get_type_display }}
                                        </span>
                                    </td>
                                    <td class="px-6 py-4 text-sm text-slate-600">{{ property.area }}</td>
                                    <td class="px-6 py-4">
                                        <p class="text-sm font-bold text-slate-800">₹{{ property.price }}</p>
                                        <p class="text-xs text-slate-400">Dep: ₹{{ property.deposit }}</p>
                                    </td>
                                    <td class="px-6 py-4">
                                        <div class="flex flex-col gap-1 text-xs" id="status-container-{{ property.id }}">
                                            <div class="flex items-center gap-2 text-slate-500 font-medium"><i class="fa-solid fa-photo-film"></i><span>{{ property.media.count }} Items</span></div>
                                            {% if property.reel_status == 'READY' and property.reel_video %}
                                                <div class="flex items-center gap-1.5 text-emerald-600 font-semibold" data-role="status-text"><i class="fa-solid fa-circle-check text-[10px]"></i><span>Reel Ready</span></div>
                                            {% elif property.reel_status == 'PROCESSING' %}
                                                <div class="flex items-center gap-1.5 text-amber-500 font-semibold animate-pulse" data-role="status-text" data-processing="true"><i class="fa-solid fa-circle-notch animate-spin text-[10px]"></i><span>Compiling Reel...</span></div>
                                            {% elif property.reel_status == 'QUEUED' %}
                                                <div class="flex items-center gap-1.5 text-blue-500 font-semibold animate-pulse" data-role="status-text" data-processing="true"><i class="fa-solid fa-clock text-[10px]"></i><span>In Queue...</span></div>
                                            {% elif property.reel_status == 'NOT_GENERATED' %}
                                                <div class="flex items-center gap-1.5 text-slate-500 font-medium" data-role="status-text"><i class="fa-solid fa-circle text-[10px] text-slate-400"></i><span>Not Generated</span></div>
                                            {% else %}
                                                <div class="flex items-center gap-1.5 text-slate-400 font-medium" data-role="status-text"><i class="fa-solid fa-circle text-[10px]"></i><span>Waiting for Media</span></div>
                                            {% endif %}
                                        </div>
                                    </td>
                                    <td class="px-6 py-4 text-right">
                                        <div class="flex items-center justify-end gap-1" id="actions-container-{{ property.id }}">
                                            {% if property.reel_status == 'READY' and property.reel_video %}
                                                <a href="{{ property.reel_video.url }}" download data-role="download-link" class="text-emerald-500 hover:text-emerald-600 p-2 rounded-xl hover:bg-emerald-50 transition-colors flex items-center justify-center w-9 h-9" title="Download Marketing Reel"><i class="fa-solid fa-circle-down text-lg"></i></a>
                                            {% elif property.reel_status == 'PROCESSING' or property.reel_status == 'QUEUED' %}
                                                <button onclick="stopReelGen('{{ property.id }}', this)" data-role="stop-button" class="text-rose-500 hover:text-rose-600 hover:bg-rose-50 p-2 rounded-xl transition-colors flex items-center justify-center w-9 h-9" title="Stop and abort compilation"><i class="fa-solid fa-circle-stop text-lg"></i></button>
                                            {% elif property.reel_status == 'NOT_GENERATED' %}
                                                <button onclick="triggerManualReelGen('{{ property.id }}', this)" class="text-indigo-500 hover:text-indigo-600 p-2 rounded-xl hover:bg-indigo-50 transition-colors flex items-center justify-center w-9 h-9" title="Generate Marketing Reel"><i class="fa-solid fa-wand-magic-sparkles text-lg"></i></button>
                                            {% else %}
                                                <button onclick="showToast('Upload files first to build a marketing video.', 'error')" class="text-slate-300 hover:text-slate-400 p-2 rounded-xl hover:bg-slate-100 transition-colors flex items-center justify-center w-9 h-9" title="Requires media attachments"><i class="fa-solid fa-wand-magic-sparkles"></i></button>
                                            {% endif %}

                                            <button onclick="showEditView('{{ property.id }}', '{% url 'get_property' property.id %}')" class="text-slate-400 hover:text-indigo-600 p-2 rounded-xl hover:bg-slate-50 transition-all flex items-center justify-center w-9 h-9" title="Edit Listing"><i class="fa-solid fa-pen-to-square"></i></button>
                                            <button type="button" onclick="handleDeleteConfirmation('{{ property.id }}', '{{ property.property_name|escapejs }}')" class="text-slate-400 hover:text-rose-600 p-2 rounded-xl hover:bg-rose-50 transition-colors flex items-center justify-center w-9 h-9" title="Delete Listing"><i class="fa-solid fa-trash"></i></button>
                                            <form id="delete-form-{{ property.id }}" method="POST" action="{% url 'delete_property' property.id %}" class="hidden">{% csrf_token %}</form>
                                        </div>
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- ADD & EDIT PROPERTY WORKSPACE PANEL -->
                <div id="form-view" class="hidden">
                    <button onclick="showListView()" class="mb-6 flex items-center gap-2 text-slate-500 hover:text-indigo-600 transition-colors font-medium">
                        <i class="fa-solid fa-arrow-left"></i><span>Back to Listings</span>
                    </button>

                    <form onsubmit="handleFormSubmit(event)" id="property-form">
                        {% csrf_token %}
                        <input type="hidden" name="property_id" id="prop-id" value="">
                        <input type="hidden" name="poster_index" id="poster-index" value="0">

                        <div class="grid grid-cols-1 xl:grid-cols-3 gap-8">
                            <div class="xl:col-span-2 space-y-6">
                                <div class="bg-white p-8 rounded-3xl border border-slate-200 shadow-sm">
                                    <h3 class="text-lg font-bold mb-6 flex items-center gap-2"><i class="fa-solid fa-circle-info text-indigo-500"></i> Basic Information</h3>
                                    <div class="space-y-4">
                                        <div>
                                            <label class="block text-sm font-semibold text-slate-700 mb-1">Property Name</label>
                                            <input type="text" name="property_name" id="prop-name" required placeholder="e.g. Modern Sunset Villa" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none">
                                        </div>
                                        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                                            <div>
                                                <label class="block text-sm font-semibold text-slate-700 mb-1">Property Category</label>
                                                <select name="building_type" id="prop-building-type" required class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none bg-white">
                                                    <option value="FLAT">Flat</option>
                                                    <option value="HOUSE">House</option>
                                                    <option value="BUNGLOW">Bungalow</option>
                                                    <option value="TENNAMENT">Tenement</option>
                                                </select>
                                            </div>
                                            <div>
                                                <label class="block text-sm font-semibold text-slate-700 mb-1">Furnishing Type</label>
                                                <select name="type" id="prop-type" required class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none bg-white">
                                                    <option value="FULL">Full Furnished</option>
                                                    <option value="SEMI">Semi Furnished</option>
                                                    <option value="UNFURNISHED">Unfurnished</option>
                                                </select>
                                            </div>
                                            <div>
                                                <label class="block text-sm font-semibold text-slate-700 mb-1">Nearby Area / Locality</label>
                                                <input type="text" name="area" id="prop-area" required placeholder="e.g. Bandra West" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none">
                                            </div>
                                        </div>
                                        <div>
                                            <label class="block text-sm font-semibold text-slate-700 mb-1">Full Location Address</label>
                                            <input type="text" name="location" id="prop-location" required placeholder="Street name, Building No, Landmark" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none">
                                        </div>
                                        <div>
                                            <label class="block text-sm font-semibold text-slate-700 mb-1">Description</label>
                                            <textarea name="description" id="prop-description" rows="4" required placeholder="Describe features..." class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none resize-none"></textarea>
                                        </div>
                                    </div>
                                </div>

                                <div class="bg-white p-8 rounded-3xl border border-slate-200 shadow-sm">
                                    <h3 class="text-lg font-bold mb-6 flex items-center gap-2"><i class="fa-solid fa-users text-indigo-500"></i> Target Tenant Categories</h3>
                                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                                        <label class="flex items-center gap-3 p-4 border border-slate-200 rounded-2xl cursor-pointer hover:bg-slate-50">
                                            <input type="checkbox" name="suitable_for_family" id="suit-family" class="w-5 h-5 accent-indigo-600 rounded">
                                            <div><span class="text-sm font-bold text-slate-800 block">Family</span><span class="text-[10px] text-slate-400">Suitable for Families</span></div>
                                        </label>
                                        <label class="flex items-center gap-3 p-4 border border-slate-200 rounded-2xl cursor-pointer hover:bg-slate-50">
                                            <input type="checkbox" name="suitable_for_bachelors_boys" id="suit-boys" class="w-5 h-5 accent-indigo-600 rounded">
                                            <div><span class="text-sm font-bold text-slate-800 block">Bachelor Boys</span><span class="text-[10px] text-slate-400">Suitable for Boys</span></div>
                                        </label>
                                        <label class="flex items-center gap-3 p-4 border border-slate-200 rounded-2xl cursor-pointer hover:bg-slate-50">
                                            <input type="checkbox" name="suitable_for_bachelors_girls" id="suit-girls" class="w-5 h-5 accent-indigo-600 rounded">
                                            <div><span class="text-sm font-bold text-slate-800 block">Bachelor Girls</span><span class="text-[10px] text-slate-400">Suitable for Girls</span></div>
                                        </label>
                                    </div>
                                </div>

                                <div class="bg-white p-8 rounded-3xl border border-slate-200 shadow-sm">
                                    <h3 class="text-lg font-bold mb-6 flex items-center gap-2"><i class="fa-solid fa-sliders text-indigo-500"></i> Structured Specifications & Features</h3>
                                    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                                        <div>
                                            <label class="block text-xs font-bold text-slate-400 uppercase mb-2">Property Floor</label>
                                            <input type="text" name="property_floor" id="floor-number" placeholder="e.g. 3rd Floor" class="w-full px-4 py-3 rounded-xl border border-slate-200 outline-none focus:ring-2 focus:ring-indigo-500">
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-slate-400 uppercase mb-2">Total Floors in Building</label>
                                            <input type="text" name="total_floors" id="floor-total" placeholder="e.g. 5 Floors" class="w-full px-4 py-3 rounded-xl border border-slate-200 outline-none focus:ring-2 focus:ring-indigo-500">
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-slate-400 uppercase mb-2">Parking Space</label>
                                            <select name="parking_type" id="parking-type" class="w-full px-4 py-3 rounded-xl border border-slate-200 outline-none focus:ring-2 focus:ring-indigo-500 bg-white">
                                                <option value="NONE">None</option>
                                                <option value="TWO_WHEELER">Two Wheeler Only</option>
                                                <option value="FOUR_WHEELER">Four Wheeler Only</option>
                                                <option value="BOTH">Both</option>
                                            </select>
                                        </div>
                                    </div>

                                    <div class="mt-8 border-t border-slate-100 pt-6">
                                        <h4 class="text-xs font-bold text-slate-400 uppercase mb-4">Appliances & Furnishing Counters</h4>
                                        <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
                                            <div class="p-3 border border-slate-100 rounded-2xl bg-slate-50/50 flex flex-col items-center"><span class="text-xs font-bold text-slate-600 mb-2">AC Unit Count</span><input type="number" name="ac_count" id="count-ac" min="0" value="0" class="w-20 text-center px-2 py-1 border border-slate-200 rounded-lg"></div>
                                            <div class="p-3 border border-slate-100 rounded-2xl bg-slate-50/50 flex flex-col items-center"><span class="text-xs font-bold text-slate-600 mb-2">Bed Count</span><input type="number" name="bed_count" id="count-bed" min="0" value="0" class="w-20 text-center px-2 py-1 border border-slate-200 rounded-lg"></div>
                                            <div class="p-3 border border-slate-100 rounded-2xl bg-slate-50/50 flex flex-col items-center"><span class="text-xs font-bold text-slate-600 mb-2">Sofa Seats</span><input type="number" name="sofa_count" id="count-sofa" min="0" value="0" class="w-20 text-center px-2 py-1 border border-slate-200 rounded-lg"></div>
                                            <div class="p-3 border border-slate-100 rounded-2xl bg-slate-50/50 flex flex-col items-center"><span class="text-xs font-bold text-slate-600 mb-2">Wardrobes</span><input type="number" name="wardrobe_count" id="count-wardrobe" min="0" value="0" class="w-20 text-center px-2 py-1 border border-slate-200 rounded-lg"></div>
                                            <div class="p-3 border border-slate-100 rounded-2xl bg-slate-50/50 flex flex-col items-center"><span class="text-xs font-bold text-slate-600 mb-2">Geysers</span><input type="number" name="geyser_count" id="count-geyser" min="0" value="0" class="w-20 text-center px-2 py-1 border border-slate-200 rounded-lg"></div>
                                        </div>
                                    </div>

                                    <div class="mt-8 border-t border-slate-100 pt-6">
                                        <h4 class="text-xs font-bold text-slate-400 uppercase mb-4">Other Features</h4>
                                        <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
                                            <label class="flex items-center gap-2 px-3 py-2 border rounded-xl cursor-pointer hover:bg-slate-50"><input type="checkbox" name="has_lift" id="feat-lift" class="w-4 h-4 accent-indigo-600"><span class="text-xs font-bold text-slate-600">Elevator/Lift</span></label>
                                            <label class="flex items-center gap-2 px-3 py-2 border rounded-xl cursor-pointer hover:bg-slate-50"><input type="checkbox" name="has_modular_kitchen" id="feat-kitchen" class="w-4 h-4 accent-indigo-600"><span class="text-xs font-bold text-slate-600">Modular Kitchen</span></label>
                                            <label class="flex items-center gap-2 px-3 py-2 border rounded-xl cursor-pointer hover:bg-slate-50"><input type="checkbox" name="has_fridge" id="feat-fridge" class="w-4 h-4 accent-indigo-600"><span class="text-xs font-bold text-slate-600">Refrigerator</span></label>
                                            <label class="flex items-center gap-2 px-3 py-2 border rounded-xl cursor-pointer hover:bg-slate-50"><input type="checkbox" name="has_tv" id="feat-tv" class="w-4 h-4 accent-indigo-600"><span class="text-xs font-bold text-slate-600">Television</span></label>
                                            <label class="flex items-center gap-2 px-3 py-2 border rounded-xl cursor-pointer hover:bg-slate-50"><input type="checkbox" name="has_washing_machine" id="feat-wm" class="w-4 h-4 accent-indigo-600"><span class="text-xs font-bold text-slate-600">Washing M/C</span></label>
                                            <label class="flex items-center gap-2 px-3 py-2 border rounded-xl cursor-pointer hover:bg-slate-50"><input type="checkbox" name="has_wifi" id="feat-wifi" class="w-4 h-4 accent-indigo-600"><span class="text-xs font-bold text-slate-600">Wi-Fi Internet</span></label>
                                        </div>
                                    </div>
                                </div>

                                <div class="bg-white p-8 rounded-3xl border border-slate-200 shadow-sm">
                                    <h3 class="text-lg font-bold mb-6 flex items-center gap-2"><i class="fa-solid fa-indian-rupee-sign text-emerald-500"></i> Pricing & Legal (Autofills)</h3>
                                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                                        <div>
                                            <label class="block text-sm font-semibold text-slate-700 mb-1">Price (Rent)</label>
                                            <div class="relative"><span class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 font-bold">₹</span><input type="number" name="price" id="prop-price" step="0.01" required oninput="syncPricing(this.value)" class="w-full pl-8 pr-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-emerald-500 outline-none"></div>
                                        </div>
                                        <div>
                                            <label class="block text-sm font-semibold text-slate-700 mb-1">Deposit</label>
                                            <div class="relative"><span class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 font-bold">₹</span><input type="number" name="deposit" id="prop-deposit" step="0.01" required class="w-full pl-8 pr-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-emerald-500 outline-none"></div>
                                        </div>
                                        <div>
                                            <label class="block text-sm font-semibold text-slate-700 mb-1">Brokerage</label>
                                            <input type="text" name="brokerage" id="prop-brokerage" required placeholder="e.g. 1 Month" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-emerald-500 outline-none">
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div class="space-y-6">
                                <div class="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
                                    <h3 class="text-lg font-bold mb-6">Media Files</h3>
                                    <div id="dropzone" class="border-2 border-dashed border-slate-200 rounded-2xl p-6 text-center hover:border-indigo-400 hover:bg-indigo-50 transition-all cursor-pointer">
                                        <input type="file" name="files" id="file-input" multiple class="hidden" accept="image/*,video/*">
                                        <div onclick="document.getElementById('file-input').click()">
                                            <i class="fa-solid fa-cloud-arrow-up text-indigo-600 text-2xl mb-2"></i>
                                            <p class="text-sm font-bold text-slate-700">Add New Media</p>
                                        </div>
                                    </div>
                                    <div class="mt-6 space-y-4">
                                        <div id="existing-media-list" class="space-y-2"></div>
                                        <hr class="border-slate-100">
                                        <div id="new-media-list" class="space-y-2"></div>
                                    </div>
                                    <div class="mt-8 space-y-3">
                                        <button type="submit" id="save-btn" class="w-full bg-slate-900 text-white py-4 rounded-2xl font-bold hover:bg-slate-800 transition-all shadow-lg flex items-center justify-center gap-2"><i class="fa-solid fa-check"></i><span id="save-btn-text">Save Listing</span></button>
                                        <button type="button" onclick="showListView()" class="w-full bg-slate-100 text-slate-600 py-4 rounded-2xl font-bold hover:bg-slate-200 transition-all text-center">Discard</button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </form>
                </div>
            </div>
        </main>
    </div>

    <script>
        const listView = document.getElementById('list-view');
        const formView = document.getElementById('form-view');
        const pageTitle = document.getElementById('page-title');
        const fileInput = document.getElementById('file-input');
        const posterInput = document.getElementById('poster-index');
        const propertyForm = document.getElementById('property-form');
        const existingMediaList = document.getElementById('existing-media-list');
        const newMediaList = document.getElementById('new-media-list');
        let selectedFiles = [];
        let statusPollInterval = null;

        function showToast(message, type = 'success') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = `flex items-center gap-3 px-5 py-4 rounded-2xl border bg-white shadow-xl pointer-events-auto transform transition-all duration-300 translate-x-12 opacity-0`;
            let colorClasses = type === 'error' ? 'border-rose-100 text-rose-800' : (type === 'info' ? 'border-blue-100 text-blue-800' : 'border-emerald-100 text-emerald-800');
            let icon = type === 'error' ? '<i class="fa-solid fa-circle-exclamation text-rose-500"></i>' : (type === 'info' ? '<i class="fa-solid fa-circle-notch animate-spin text-blue-500"></i>' : '<i class="fa-solid fa-circle-check text-emerald-500"></i>');
            toast.innerHTML = `<div class="text-lg">${icon}</div><div class="text-sm font-bold ${colorClasses}">${message}</div>`;
            container.appendChild(toast);
            setTimeout(() => toast.classList.remove('translate-x-12', 'opacity-0'), 50);
            setTimeout(() => { toast.classList.add('opacity-0', 'translate-y-2'); setTimeout(() => toast.remove(), 300); }, 4000);
        }

        let confirmPromiseResolver = null;
        function showCustomConfirm(title, message) {
            document.getElementById('confirm-title').innerText = title;
            document.getElementById('confirm-message').innerText = message;
            const modal = document.getElementById('custom-confirm-modal');
            const box = document.getElementById('confirm-modal-box');
            modal.classList.remove('hidden');
            setTimeout(() => box.classList.remove('scale-95', 'opacity-0'), 50);
            return new Promise(resolve => { confirmPromiseResolver = resolve; });
        }
        function closeConfirmModal(outcome) {
            const modal = document.getElementById('custom-confirm-modal');
            const box = document.getElementById('confirm-modal-box');
            box.classList.add('scale-95', 'opacity-0');
            setTimeout(() => { modal.classList.add('hidden'); if (confirmPromiseResolver) { confirmPromiseResolver(outcome); confirmPromiseResolver = null; } }, 300);
        }
        document.getElementById('confirm-cancel-btn').addEventListener('click', () => closeConfirmModal(false));
        document.getElementById('confirm-action-btn').addEventListener('click', () => closeConfirmModal(true));

        function showAddView() {
            listView.classList.add('hidden'); formView.classList.remove('hidden'); pageTitle.innerText = "New Property Listing";
            const saveBtn = document.getElementById('save-btn');
            saveBtn.disabled = false; saveBtn.classList.remove('opacity-50');
            document.getElementById('save-btn-text').innerText = "Save Listing";
            propertyForm.reset(); document.getElementById('prop-id').value = "";
            existingMediaList.innerHTML = ""; selectedFiles = []; renderNewMedia();
        }

        async function showEditView(id, fetchUrl) {
            listView.classList.add('hidden'); formView.classList.remove('hidden'); pageTitle.innerText = "Edit Listing";
            const saveBtn = document.getElementById('save-btn');
            saveBtn.disabled = false; saveBtn.classList.remove('opacity-50');
            document.getElementById('save-btn-text').innerText = "Update Listing";

            try {
                const response = await fetch(fetchUrl);
                if (!response.ok) throw new Error('Data fetch failed');
                const data = await response.json();
                document.getElementById('prop-id').value = data.id;
                document.getElementById('prop-name').value = data.property_name;
                document.getElementById('prop-building-type').value = data.building_type || 'FLAT';
                document.getElementById('prop-type').value = data.type;
                document.getElementById('prop-area').value = data.area;
                document.getElementById('prop-location').value = data.location;
                document.getElementById('prop-price').value = data.price;
                document.getElementById('prop-deposit').value = data.deposit;
                document.getElementById('prop-brokerage').value = data.brokerage;
                document.getElementById('prop-description').value = data.description;
                document.getElementById('suit-family').checked = data.suitable_for_family;
                document.getElementById('suit-boys').checked = data.suitable_for_bachelors_boys;
                document.getElementById('suit-girls').checked = data.suitable_for_bachelors_girls;
                document.getElementById('feat-lift').checked = data.has_lift;
                document.getElementById('floor-number').value = data.property_floor;
                document.getElementById('floor-total').value = data.total_floors;
                document.getElementById('parking-type').value = data.parking_type;
                document.getElementById('count-ac').value = data.ac_count;
                document.getElementById('count-bed').value = data.bed_count;
                document.getElementById('count-sofa').value = data.sofa_count;
                document.getElementById('count-wardrobe').value = data.wardrobe_count;
                document.getElementById('count-geyser').value = data.geyser_count;
                document.getElementById('feat-kitchen').checked = data.has_modular_kitchen;
                document.getElementById('feat-fridge').checked = data.has_fridge;
                document.getElementById('feat-tv').checked = data.has_tv;
                document.getElementById('feat-wm').checked = data.has_washing_machine;
                document.getElementById('feat-wifi').checked = data.has_wifi;
                renderExistingMedia(data.media); selectedFiles = []; renderNewMedia();
            } catch (err) { showToast("Could not retrieve property record details.", "error"); }
        }

        function showListView() { formView.classList.add('hidden'); listView.classList.remove('hidden'); pageTitle.innerText = "Property Listings"; }
        function syncPricing(val) { document.getElementById('prop-deposit').value = val; document.getElementById('prop-brokerage').value = val; }

        fileInput.addEventListener('change', (e) => {
            selectedFiles = Array.from(e.target.files).map((file, index) => ({
                id: index, name: file.name, type: file.type.startsWith('image/') ? 'IMAGE' : 'VIDEO',
                url: file.type.startsWith('image/') ? URL.createObjectURL(file) : null
            }));
            renderNewMedia();
        });
        function setPoster(index) { posterInput.value = index; renderNewMedia(); }

        function renderExistingMedia(media) {
            existingMediaList.innerHTML = media.length > 0 ? '<p class="text-xs font-bold text-slate-400 uppercase mb-2">Current Media Files</p>' : '';
            media.forEach(m => {
                const item = document.createElement('div');
                item.className = `flex items-center gap-3 p-3 rounded-2xl border bg-white border-slate-100 shadow-sm`;
                item.innerHTML = `<div class="w-10 h-10 rounded-lg bg-slate-100 overflow-hidden">${m.type === 'IMAGE' ? `<img src="${m.url}" class="w-full h-full object-cover">` : `<div class="w-full h-full flex items-center justify-center bg-slate-900"><i class="fa-solid fa-play text-[10px] text-white"></i></div>`}</div><div class="flex-1 min-w-0"><p class="text-[10px] font-bold text-slate-800 truncate">ID: ${m.id}</p>${m.is_poster ? '<span class="text-[8px] font-bold text-indigo-600 bg-indigo-50 px-1.5 py-0.5 rounded uppercase">Poster</span>' : ''}</div><button type="button" onclick="deleteExistingMedia(${m.id}, this)" class="w-8 h-8 rounded-lg flex items-center justify-center text-slate-300 hover:text-rose-500 transition-colors"><i class="fa-solid fa-trash-can text-sm"></i></button>`;
                existingMediaList.appendChild(item);
            });
        }

        async function deleteExistingMedia(mediaId, btnElement) {
            if (!await showCustomConfirm("Delete Media File?", "This resource is permanently removed from the server.")) return;
            try {
                const response = await fetch(`/admn/media/delete/${mediaId}/`, { method: 'POST', headers: { 'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value } });
                const result = await response.json();
                if (result.status === 'success') { btnElement.closest('div').remove(); showToast("Resource successfully removed."); }
            } catch (err) { showToast("Connection to host failed.", "error"); }
        }

        function renderNewMedia() {
            newMediaList.innerHTML = selectedFiles.length > 0 ? '<p class="text-xs font-bold text-slate-400 uppercase mb-2">New Files Added</p>' : '';
            const currentIndex = parseInt(posterInput.value);
            selectedFiles.forEach((file, index) => {
                const isPoster = index === currentIndex;
                const item = document.createElement('div');
                item.className = `flex items-center gap-3 p-3 rounded-2xl border ${isPoster ? 'border-indigo-500 bg-indigo-50' : 'border-slate-100 bg-slate-50'}`;
                item.innerHTML = `<div class="w-10 h-10 rounded-lg bg-slate-200 overflow-hidden">${file.url ? `<img src="${file.url}" class="w-full h-full object-cover">` : `<div class="w-full h-full flex items-center justify-center"><i class="fa-solid fa-video text-slate-400 text-[10px]"></i></div>`}</div><div class="flex-1 truncate"><p class="text-[10px] font-bold truncate">${file.name}</p></div><button type="button" onclick="setPoster(${index})" class="w-8 h-8 rounded-lg flex items-center justify-center ${isPoster ? 'text-indigo-600' : 'text-slate-300 hover:text-indigo-400'}"><i class="fa-solid fa-star text-sm"></i></button>`;
                newMediaList.appendChild(item);
            });
        }

        async function handleDeleteConfirmation(id, name) {
            if (await showCustomConfirm("Delete Listing?", `Permanently delete "${name}"?`)) {
                document.getElementById(`delete-form-${id}`).submit();
            }
        }

        async function handleFormSubmit(event) {
            event.preventDefault();
            const saveBtn = document.getElementById('save-btn');
            saveBtn.disabled = true; saveBtn.classList.add('opacity-50');
            try {
                const response = await fetch('{% url "save_property" %}', {
                    method: 'POST', body: new FormData(event.target),
                    headers: { 'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value }
                });
                const result = await response.json();
                if (result.status === 'success') {
                    showToast("Success! Listing saved.");
                    setTimeout(() => { window.location.href = '{% url "admin_dashboard" %}'; }, 800);
                } else {
                    showToast('Submission rejected: ' + (result.error || 'Unknown error'), "error");
                    saveBtn.disabled = false; saveBtn.classList.remove('opacity-50');
                }
            } catch (err) {
                showToast('Error occurred while saving.', "error");
                saveBtn.disabled = false; saveBtn.classList.remove('opacity-50');
            }
        }

        function pollProcessingReels() {
            document.querySelectorAll('#property-table-body tr').forEach(row => {
                const propertyId = row.getAttribute('data-property-id');
                const statusBlock = document.getElementById(`status-container-${propertyId}`);
                if (!statusBlock || !statusBlock.querySelector('[data-processing="true"]')) return;

                fetch(`/check-reel-status/${propertyId}/`).then(res => res.json()).then(data => {
                    if (data.status === 'READY' && data.reel_url) {
                        statusBlock.innerHTML = `<div class="flex items-center gap-2 text-slate-500 font-medium"><i class="fa-solid fa-photo-film"></i><span>Active Listing</span></div><div class="flex items-center gap-1.5 text-emerald-600 font-semibold" data-role="status-text"><i class="fa-solid fa-circle-check text-[10px]"></i><span>Reel Ready</span></div>`;
                        const actionContainer = document.getElementById(`actions-container-${propertyId}`);
                        const stopBtn = actionContainer?.querySelector('[data-role="stop-button"]');
                        if (stopBtn) {
                            const dl = document.createElement('a');
                            dl.href = data.reel_url; dl.setAttribute('download', ''); dl.setAttribute('data-role', 'download-link');
                            dl.className = "text-emerald-500 hover:text-emerald-600 p-2 rounded-xl hover:bg-emerald-50 transition-colors flex items-center justify-center w-9 h-9";
                            dl.title = "Download Marketing Reel";
                            dl.innerHTML = '<i class="fa-solid fa-circle-down text-lg"></i>';
                            stopBtn.parentNode.replaceChild(dl, stopBtn);
                            showToast("Marketing reel compiled and ready!", "success");
                        }
                    } else if (data.status === 'PROCESSING') {
                        const statusText = statusBlock.querySelector('[data-role="status-text"]');
                        if (statusText && statusText.innerText.includes('In Queue')) {
                            statusText.className = "flex items-center gap-1.5 text-amber-500 font-semibold animate-pulse";
                            statusText.innerHTML = `<i class="fa-solid fa-circle-notch animate-spin text-[10px]"></i><span>Compiling Reel...</span>`;
                        }
                    }
                }).catch(() => {});
            });
        }

        document.addEventListener('DOMContentLoaded', () => {
            pollProcessingReels();
            statusPollInterval = setInterval(pollProcessingReels, 4000);
        });
        window.addEventListener('beforeunload', () => { if (statusPollInterval) clearInterval(statusPollInterval); });

        function triggerManualReelGen(propertyId, btnElement) {
            btnElement.disabled = true; btnElement.innerHTML = '<i class="fa-solid fa-circle-notch animate-spin text-indigo-500"></i>';
            fetch(`/generate-reel/${propertyId}/`).then(res => res.json()).then(data => {
                if (data.status === 'success') {
                    showToast("Synthesis dispatched!", "success");
                    const stopBtn = document.createElement('button');
                    stopBtn.setAttribute('onclick', `stopReelGen('${propertyId}', this)`);
                    stopBtn.setAttribute('data-role', 'stop-button');
                    stopBtn.className = "text-rose-500 hover:text-rose-600 hover:bg-rose-50 p-2 rounded-xl transition-colors flex items-center justify-center w-9 h-9";
                    stopBtn.innerHTML = '<i class="fa-solid fa-circle-stop text-lg"></i>';
                    btnElement.parentNode.replaceChild(stopBtn, btnElement);
                    const statusBlock = document.getElementById(`status-container-${propertyId}`);
                    if (statusBlock) statusBlock.innerHTML = `<div class="flex items-center gap-2 text-slate-500 font-medium"><i class="fa-solid fa-photo-film"></i><span>Generating Video...</span></div><div class="flex items-center gap-1.5 text-blue-500 font-semibold animate-pulse" data-role="status-text" data-processing="true"><i class="fa-solid fa-clock text-[10px]"></i><span>In Queue...</span></div>`;
                } else {
                    showToast(data.message || "Failed.", "error");
                    btnElement.disabled = false; btnElement.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles text-lg"></i>';
                }
            }).catch(() => { btnElement.disabled = false; btnElement.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles text-lg"></i>'; });
        }

        function stopReelGen(propertyId, btnElement) {
            btnElement.disabled = true; btnElement.innerHTML = '<i class="fa-solid fa-circle-notch animate-spin text-rose-500"></i>';
            fetch(`/stop-reel/${propertyId}/`).then(res => res.json()).then(data => {
                if (data.status === 'success') {
                    showToast("Stopped.", "success");
                    const genBtn = document.createElement('button');
                    genBtn.setAttribute('onclick', `triggerManualReelGen('${propertyId}', this)`);
                    genBtn.className = "text-indigo-500 hover:text-indigo-600 p-2 rounded-xl hover:bg-indigo-50 transition-colors flex items-center justify-center w-9 h-9";
                    genBtn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles text-lg"></i>';
                    btnElement.parentNode.replaceChild(genBtn, btnElement);
                    const statusBlock = document.getElementById(`status-container-${propertyId}`);
                    if (statusBlock) statusBlock.innerHTML = `<div class="flex items-center gap-2 text-slate-500 font-medium"><i class="fa-solid fa-photo-film"></i><span>Active Listing</span></div><div class="flex items-center gap-1.5 text-slate-500 font-medium" data-role="status-text"><i class="fa-solid fa-circle text-[10px] text-slate-400"></i><span>Not Generated</span></div>`;
                } else { btnElement.disabled = false; btnElement.innerHTML = '<i class="fa-solid fa-circle-stop text-lg"></i>'; }
            }).catch(() => { btnElement.disabled = false; btnElement.innerHTML = '<i class="fa-solid fa-circle-stop text-lg"></i>'; });
        }
    </script>
</body>
</html>
```

---

### 11. `templates/customers.html` *(Contained Filter Inputs + Pagination UI)*
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Customers | Admin Panel</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        body { font-family: 'Inter', sans-serif; background-color: #f1f5f9; }
        .custom-scrollbar::-webkit-scrollbar { width: 6px; }
        .custom-scrollbar::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 10px; }
    </style>
</head>
<body class="text-slate-800">
<div class="flex min-h-screen">
    <aside class="w-64 bg-slate-900 text-white flex-shrink-0 hidden lg:flex flex-col">
        <div class="p-6 flex items-center gap-3">
            <div class="bg-indigo-500 p-2 rounded-lg"><i class="fa-solid fa-house-lock text-white"></i></div>
            <span class="text-xl font-bold tracking-tight">AdminPortal</span>
        </div>
        <nav class="mt-2 flex-1 px-4 space-y-2">
            <a href="{% url 'admin_dashboard' %}" class="flex items-center gap-3 text-slate-300 hover:bg-slate-800 px-4 py-3 rounded-xl"><i class="fa-solid fa-layer-group"></i><span>Properties</span></a>
            <a href="{% url 'customer_dashboard' %}" class="flex items-center gap-3 bg-indigo-600 text-white px-4 py-3 rounded-xl"><i class="fa-solid fa-users"></i><span>Customers</span></a>
            <a href="{% url 'owner_dashboard' %}" class="flex items-center gap-3 text-slate-300 hover:bg-slate-800 px-4 py-3 rounded-xl"><i class="fa-solid fa-user-tie"></i><span>Owners</span></a>
        </nav>
    </aside>

    <main class="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header class="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-8 flex-shrink-0">
            <h1 class="text-xl font-bold text-slate-800">Customer Management</h1>
            <div class="flex items-center gap-3">
                <a href="{% url 'customer_demo_csv' %}" class="bg-white border border-slate-200 text-slate-700 px-4 py-2 rounded-lg text-sm font-semibold hover:bg-slate-50 flex items-center gap-2"><i class="fa-solid fa-file-csv"></i><span>Demo CSV</span></a>
                <a href="{% url 'export_customers_csv' %}?{{ request.GET.urlencode }}" class="bg-white border border-slate-200 text-slate-700 px-4 py-2 rounded-lg text-sm font-semibold hover:bg-slate-50 flex items-center gap-2"><i class="fa-solid fa-download"></i><span>Export</span></a>
            </div>
        </header>

        <div class="flex-1 overflow-y-auto p-8 custom-scrollbar space-y-6">
            <section class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <h2 class="text-lg font-bold mb-5">{% if edit_customer %}Edit Customer{% else %}Add Customer{% endif %}</h2>
                <form method="POST" class="grid grid-cols-1 lg:grid-cols-4 gap-4">
                    {% csrf_token %}
                    <input type="hidden" name="customer_id" value="{{ edit_customer.id|default:'' }}">
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Number *</label><input name="phone" required maxlength="13" pattern="(\+91)?[0-9]{10}" value="{{ edit_customer.phone|default:'' }}" placeholder="9876543210" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Name</label><input name="name" value="{{ edit_customer.name|default:'' }}" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Areas</label><input name="area" value="{{ edit_customer.area|default:'' }}" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Tenant Type</label><select name="tenant_type" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none bg-white"><option value="">Select</option>{% for value,label in tenant_types %}<option value="{{ value }}" {% if edit_customer.tenant_type == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">BHK</label><select name="bhk" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none bg-white"><option value="">Select</option>{% for value,label in bhk_choices %}<option value="{{ value }}" {% if edit_customer.bhk == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Person Count</label><input type="number" min="0" name="person_count" value="{{ edit_customer.person_count|default:'0' }}" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Furnishing Type</label><select name="furnishing_type" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none bg-white"><option value="">Select</option>{% for value,label in furnishing_choices %}<option value="{{ value }}" {% if edit_customer.furnishing_type == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Last Contact Date</label><input type="date" name="last_contact_date" value="{{ edit_customer.last_contact_date|date:'Y-m-d' }}" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div class="lg:col-span-4"><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Customer Detail</label><textarea name="customer_detail" rows="3" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none">{{ edit_customer.customer_detail|default:'' }}</textarea></div>
                    <div class="lg:col-span-4 flex justify-end gap-3">{% if edit_customer %}<a href="{% url 'customer_dashboard' %}" class="px-5 py-3 rounded-xl bg-slate-100 text-slate-600 font-semibold">Cancel</a>{% endif %}<button class="px-5 py-3 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700"><i class="fa-solid fa-floppy-disk mr-2"></i>Save Customer</button></div>
                </form>
            </section>

            <section class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <form method="POST" enctype="multipart/form-data" class="flex flex-wrap items-center gap-3">
                    {% csrf_token %}<input type="hidden" name="action" value="import_csv">
                    <input type="file" name="csv_file" accept=".csv" required class="text-sm">
                    <button class="px-4 py-2 rounded-lg bg-slate-900 text-white text-sm font-semibold"><i class="fa-solid fa-upload mr-2"></i>Import CSV</button>
                </form>
            </section>

            <section class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <form method="GET" class="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-3 mb-6">
                    <input name="q" value="{{ filters.q }}" placeholder="Search all" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <input name="phone" value="{{ filters.phone }}" placeholder="Number" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <input name="name" value="{{ filters.name }}" placeholder="Name" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <input name="area" value="{{ filters.area }}" placeholder="Area" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <select name="tenant_type" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200 bg-white"><option value="">Tenant Type</option>{% for value,label in tenant_types %}<option value="{{ value }}" {% if filters.tenant_type == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select>
                    <select name="bhk" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200 bg-white"><option value="">BHK</option>{% for value,label in bhk_choices %}<option value="{{ value }}" {% if filters.bhk == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select>
                    <input name="person_count" value="{{ filters.person_count }}" placeholder="Persons" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <select name="furnishing_type" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200 bg-white"><option value="">Furnishing</option>{% for value,label in furnishing_choices %}<option value="{{ value }}" {% if filters.furnishing_type == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select>
                    <input name="customer_detail" value="{{ filters.customer_detail }}" placeholder="Detail" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <input type="date" name="last_contact_date" value="{{ filters.last_contact_date }}" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <select name="per_page" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200 bg-white"><option {% if per_page == 10 %}selected{% endif %}>10</option><option {% if per_page == 25 %}selected{% endif %}>25</option><option {% if per_page == 50 %}selected{% endif %}>50</option><option {% if per_page == 100 %}selected{% endif %}>100</option></select>
                    <button class="px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold">Filter</button>
                </form>

                <form method="POST">
                    {% csrf_token %}<input type="hidden" name="action" value="delete_selected">
                    <div class="flex justify-between items-center mb-3">
                        <p class="text-sm text-slate-500">{{ page_obj.paginator.count }} customers</p>
                        <button class="px-4 py-2 rounded-lg bg-rose-600 text-white text-sm font-semibold" onclick="return confirm('Delete selected customers?')"><i class="fa-solid fa-trash mr-2"></i>Delete Selected</button>
                    </div>
                    <div class="overflow-x-auto">
                        <table class="w-full text-left border-collapse">
                            <thead><tr class="bg-slate-50 border-y border-slate-200">
                                <th class="px-4 py-3"><input type="checkbox" onclick="toggleAll(this)"></th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Number</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Name</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Area</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Need</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Detail</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Last Contact</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase text-right">Actions</th>
                            </tr></thead>
                            <tbody class="divide-y divide-slate-100">
                                {% for customer in page_obj %}
                                <tr class="hover:bg-slate-50">
                                    <td class="px-4 py-4"><input type="checkbox" name="selected_ids" value="{{ customer.id }}"></td>
                                    <td class="px-4 py-4 font-semibold"><a href="tel:{{ customer.phone }}" class="text-emerald-600 hover:text-emerald-700"><i class="fa-solid fa-phone mr-2"></i>{{ customer.phone }}</a></td>
                                    <td class="px-4 py-4">{{ customer.name|default:'-' }}</td>
                                    <td class="px-4 py-4">{{ customer.area|default:'-' }}</td>
                                    <td class="px-4 py-4 text-sm">{{ customer.get_tenant_type_display|default:'-' }} / {{ customer.get_bhk_display|default:'-' }} / {{ customer.get_furnishing_type_display|default:'-' }} / {{ customer.person_count }}</td>
                                    <td class="px-4 py-4 text-sm text-slate-500 max-w-sm">{{ customer.customer_detail|truncatechars:90|default:'-' }}</td>
                                    <td class="px-4 py-4 text-sm">{{ customer.last_contact_date|default:'-' }}</td>
                                    <td class="px-4 py-4 text-right whitespace-nowrap">
                                        <a href="{% url 'customer_dashboard' %}?edit={{ customer.id }}" class="inline-flex w-9 h-9 items-center justify-center rounded-xl text-slate-400 hover:text-indigo-600 hover:bg-indigo-50"><i class="fa-solid fa-pen-to-square"></i></a>
                                        <form method="POST" action="{% url 'delete_customer' customer.id %}" class="inline">{% csrf_token %}<button onclick="return confirm('Delete this customer?')" class="w-9 h-9 rounded-xl text-slate-400 hover:text-rose-600 hover:bg-rose-50"><i class="fa-solid fa-trash"></i></button></form>
                                    </td>
                                </tr>
                                {% empty %}
                                <tr><td colspan="8" class="px-4 py-8 text-center text-slate-400">No customers found.</td></tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </form>

                {% if page_obj.has_other_pages %}
                <div class="flex items-center justify-between pt-4 mt-4 border-t border-slate-100 text-sm">
                    <span class="text-slate-500">Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}</span>
                    <div class="flex gap-2">
                        {% if page_obj.has_previous %}<a href="?page={{ page_obj.previous_page_number }}&per_page={{ per_page }}" class="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 font-semibold">Previous</a>{% endif %}
                        {% if page_obj.has_next %}<a href="?page={{ page_obj.next_page_number }}&per_page={{ per_page }}" class="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 font-semibold">Next</a>{% endif %}
                    </div>
                </div>
                {% endif %}
            </section>
        </div>
    </main>
</div>
<script>function toggleAll(source) { document.querySelectorAll('input[name="selected_ids"]').forEach(input => input.checked = source.checked); }</script>
</body>
</html>
```

---

### 12. `templates/owners.html` *(Contained Filter Inputs + Pagination UI)*
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Owners | Admin Panel</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        body { font-family: 'Inter', sans-serif; background-color: #f1f5f9; }
        .custom-scrollbar::-webkit-scrollbar { width: 6px; }
        .custom-scrollbar::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 10px; }
    </style>
</head>
<body class="text-slate-800">
<div class="flex min-h-screen">
    <aside class="w-64 bg-slate-900 text-white flex-shrink-0 hidden lg:flex flex-col">
        <div class="p-6 flex items-center gap-3">
            <div class="bg-indigo-500 p-2 rounded-lg"><i class="fa-solid fa-house-lock text-white"></i></div>
            <span class="text-xl font-bold tracking-tight">AdminPortal</span>
        </div>
        <nav class="mt-2 flex-1 px-4 space-y-2">
            <a href="{% url 'admin_dashboard' %}" class="flex items-center gap-3 text-slate-300 hover:bg-slate-800 px-4 py-3 rounded-xl"><i class="fa-solid fa-layer-group"></i><span>Properties</span></a>
            <a href="{% url 'customer_dashboard' %}" class="flex items-center gap-3 text-slate-300 hover:bg-slate-800 px-4 py-3 rounded-xl"><i class="fa-solid fa-users"></i><span>Customers</span></a>
            <a href="{% url 'owner_dashboard' %}" class="flex items-center gap-3 bg-indigo-600 text-white px-4 py-3 rounded-xl"><i class="fa-solid fa-user-tie"></i><span>Owners</span></a>
        </nav>
    </aside>

    <main class="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header class="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-8 flex-shrink-0">
            <h1 class="text-xl font-bold text-slate-800">Owner Management</h1>
            <div class="flex items-center gap-3">
                <a href="{% url 'owner_demo_csv' %}" class="bg-white border border-slate-200 text-slate-700 px-4 py-2 rounded-lg text-sm font-semibold hover:bg-slate-50 flex items-center gap-2"><i class="fa-solid fa-file-csv"></i><span>Demo CSV</span></a>
                <a href="{% url 'export_owners_csv' %}?{{ request.GET.urlencode }}" class="bg-white border border-slate-200 text-slate-700 px-4 py-2 rounded-lg text-sm font-semibold hover:bg-slate-50 flex items-center gap-2"><i class="fa-solid fa-download"></i><span>Export</span></a>
            </div>
        </header>

        <div class="flex-1 overflow-y-auto p-8 custom-scrollbar space-y-6">
            <section class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <h2 class="text-lg font-bold mb-5">{% if edit_owner %}Edit Owner{% else %}Add Owner{% endif %}</h2>
                <form method="POST" class="grid grid-cols-1 lg:grid-cols-4 gap-4">
                    {% csrf_token %}
                    <input type="hidden" name="owner_id" value="{{ edit_owner.id|default:'' }}">
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Number *</label><input name="phone" required maxlength="13" pattern="(\+91)?[0-9]{10}" value="{{ edit_owner.phone|default:'' }}" placeholder="9876543210" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Name</label><input name="name" value="{{ edit_owner.name|default:'' }}" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Location Link</label><input type="url" name="location_link" value="{{ edit_owner.location_link|default:'' }}" placeholder="https://maps.google.com/..." class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">BHK Type</label><select name="bhk_type" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none bg-white"><option value="">Select</option>{% for value,label in bhk_choices %}<option value="{{ value }}" {% if edit_owner.bhk_type == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select></div>
                    <div><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Last Contacted</label><input type="date" name="last_contacted" value="{{ edit_owner.last_contacted|date:'Y-m-d' }}" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none"></div>
                    <div class="lg:col-span-3"><label class="block text-xs font-bold text-slate-500 uppercase mb-1">Choose Properties</label><select name="properties" multiple size="5" class="w-full px-4 py-3 rounded-xl border border-slate-200 focus:ring-2 focus:ring-indigo-500 outline-none">{% for property in properties %}<option value="{{ property.id }}" {% if property.id in selected_property_ids %}selected{% endif %}>{{ property.property_name }} - {{ property.area }}</option>{% endfor %}</select></div>
                    <div class="lg:col-span-4 flex justify-end gap-3">{% if edit_owner %}<a href="{% url 'owner_dashboard' %}" class="px-5 py-3 rounded-xl bg-slate-100 text-slate-600 font-semibold">Cancel</a>{% endif %}<button class="px-5 py-3 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700"><i class="fa-solid fa-floppy-disk mr-2"></i>Save Owner</button></div>
                </form>
            </section>

            <section class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <form method="POST" enctype="multipart/form-data" class="flex flex-wrap items-center gap-3">
                    {% csrf_token %}<input type="hidden" name="action" value="import_csv">
                    <input type="file" name="csv_file" accept=".csv" required class="text-sm">
                    <button class="px-4 py-2 rounded-lg bg-slate-900 text-white text-sm font-semibold"><i class="fa-solid fa-upload mr-2"></i>Import CSV</button>
                </form>
            </section>

            <section class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <form method="GET" class="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-3 mb-6">
                    <input name="q" value="{{ filters.q }}" placeholder="Search all" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <input name="phone" value="{{ filters.phone }}" placeholder="Number" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <input name="name" value="{{ filters.name }}" placeholder="Name" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <input name="location_link" value="{{ filters.location_link }}" placeholder="Location link" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <select name="bhk_type" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200 bg-white"><option value="">BHK</option>{% for value,label in bhk_choices %}<option value="{{ value }}" {% if filters.bhk_type == value %}selected{% endif %}>{{ label }}</option>{% endfor %}</select>
                    <input type="date" name="last_contacted" value="{{ filters.last_contacted }}" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200">
                    <select name="property" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200 bg-white"><option value="">Property</option>{% for property in properties %}<option value="{{ property.id }}" {% if filters.property == property.id|stringformat:'s' %}selected{% endif %}>{{ property.property_name }}</option>{% endfor %}</select>
                    <select name="per_page" class="w-full min-w-0 px-3 py-2 rounded-lg border border-slate-200 bg-white"><option {% if per_page == 10 %}selected{% endif %}>10</option><option {% if per_page == 25 %}selected{% endif %}>25</option><option {% if per_page == 50 %}selected{% endif %}>50</option><option {% if per_page == 100 %}selected{% endif %}>100</option></select>
                    <button class="px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold">Filter</button>
                </form>

                <form method="POST">
                    {% csrf_token %}<input type="hidden" name="action" value="delete_selected">
                    <div class="flex justify-between items-center mb-3">
                        <p class="text-sm text-slate-500">{{ page_obj.paginator.count }} owners</p>
                        <button class="px-4 py-2 rounded-lg bg-rose-600 text-white text-sm font-semibold" onclick="return confirm('Delete selected owners?')"><i class="fa-solid fa-trash mr-2"></i>Delete Selected</button>
                    </div>
                    <div class="overflow-x-auto">
                        <table class="w-full text-left border-collapse">
                            <thead><tr class="bg-slate-50 border-y border-slate-200">
                                <th class="px-4 py-3"><input type="checkbox" onclick="toggleAll(this)"></th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Number</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Name</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Location</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">BHK</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Properties</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase">Last Contacted</th>
                                <th class="px-4 py-3 text-xs font-bold text-slate-500 uppercase text-right">Actions</th>
                            </tr></thead>
                            <tbody class="divide-y divide-slate-100">
                                {% for owner in page_obj %}
                                <tr class="hover:bg-slate-50">
                                    <td class="px-4 py-4"><input type="checkbox" name="selected_ids" value="{{ owner.id }}"></td>
                                    <td class="px-4 py-4 font-semibold"><a href="tel:{{ owner.phone }}" class="text-emerald-600 hover:text-emerald-700"><i class="fa-solid fa-phone mr-2"></i>{{ owner.phone }}</a></td>
                                    <td class="px-4 py-4">{{ owner.name|default:'-' }}</td>
                                    <td class="px-4 py-4">{% if owner.location_link %}<a href="{{ owner.location_link }}" target="_blank" class="text-indigo-600 hover:text-indigo-700"><i class="fa-solid fa-map-location-dot mr-2"></i>Open</a>{% else %}-{% endif %}</td>
                                    <td class="px-4 py-4">{{ owner.get_bhk_type_display|default:'-' }}</td>
                                    <td class="px-4 py-4">
                                        <div class="flex flex-wrap gap-2">
                                            {% for property in owner.properties.all %}
                                                <a href="{% url 'property_detail' property.id %}" class="px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-semibold hover:bg-indigo-100">{{ property.property_name }}</a>
                                            {% empty %}
                                                <span class="text-slate-400 text-sm">No property linked</span>
                                            {% endfor %}
                                        </div>
                                    </td>
                                    <td class="px-4 py-4 text-sm">{{ owner.last_contacted|default:'-' }}</td>
                                    <td class="px-4 py-4 text-right whitespace-nowrap">
                                        <a href="{% url 'owner_dashboard' %}?edit={{ owner.id }}" class="inline-flex w-9 h-9 items-center justify-center rounded-xl text-slate-400 hover:text-indigo-600 hover:bg-indigo-50"><i class="fa-solid fa-pen-to-square"></i></a>
                                        <form method="POST" action="{% url 'delete_owner' owner.id %}" class="inline">{% csrf_token %}<button onclick="return confirm('Delete this owner?')" class="w-9 h-9 rounded-xl text-slate-400 hover:text-rose-600 hover:bg-rose-50"><i class="fa-solid fa-trash"></i></button></form>
                                    </td>
                                </tr>
                                {% empty %}
                                <tr><td colspan="8" class="px-4 py-8 text-center text-slate-400">No owners found.</td></tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </form>

                {% if page_obj.has_other_pages %}
                <div class="flex items-center justify-between pt-4 mt-4 border-t border-slate-100 text-sm">
                    <span class="text-slate-500">Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}</span>
                    <div class="flex gap-2">
                        {% if page_obj.has_previous %}<a href="?page={{ page_obj.previous_page_number }}&per_page={{ per_page }}" class="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 font-semibold">Previous</a>{% endif %}
                        {% if page_obj.has_next %}<a href="?page={{ page_obj.next_page_number }}&per_page={{ per_page }}" class="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 font-semibold">Next</a>{% endif %}
                    </div>
                </div>
                {% endif %}
            </section>
        </div>
    </main>
</div>
<script>function toggleAll(source) { document.querySelectorAll('input[name="selected_ids"]').forEach(input => input.checked = source.checked); }</script>
</body>
</html>
```

---

### 13. `templates/404.html`
```html
<!DOCTYPE html>
<html>
<head>
    <title>Page Not Found</title>
</head>
<body style="font-family:sans-serif;text-align:center;padding:50px;">
    <h1>404 - Page Not Found</h1>
    <p>Oops! This page doesn't exist.</p>
    <a href="/">Go Home</a>
</body>
</html>
```

---

### 14. Required Next Steps (Migrations & Verification)

1. **Create the 3 new template files** inside your app's `templates/` folder:
   * `templates/profile.html`
   * `templates/owner_index.html`
   * `templates/owner_add_property.html`

2. **Run Django migrations** (because `Property` now has `building_type`, `posted_by`, and `poster_role`):
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```
   *(All three new fields have safe defaults/`null=True`, so existing properties in your database will migrate cleanly without prompts or data loss.)*

3. **Start the server and verify**:
   ```bash
   python manage.py runserver
   ```
   * **Guest on `/`**: Login popup opens once per session; closing it lets you browse/filter; clicking any property card prompts login and redirects to `/property/<id>/` after login/register.
   * **Logged-in user on `/`**: No "Add Property" button on user screen; clicking **Profile** opens `/profile/`.
   * **Profile `/profile/`**: Edit details or click **Owner / Agent Login** to open `/owner/` (**My Properties**).
   * **Owner/Agent `/owner/` & `/owner/add/`**: Uses the new Owner/Agent index and Add Property page (never redirects to `/admn/`).