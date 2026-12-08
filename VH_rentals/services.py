"""Shared, validated property writes for the owner and admin experiences."""
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit

from django.db import transaction

from .models import Area, Property, PropertyMedia


BOOLEAN_FIELDS = (
    'suitable_for_family', 'suitable_for_bachelors_boys', 'suitable_for_bachelors_girls',
    'has_lift', 'has_modular_kitchen', 'has_fridge', 'has_tv',
    'has_washing_machine', 'has_wifi', 'has_gas_line',
)
COUNT_FIELDS = ('ac_count', 'bed_count', 'sofa_count', 'wardrobe_count', 'geyser_count')
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.avif'}
VIDEO_EXTENSIONS = {'.mp4', '.webm', '.mov'}
MAX_FILE_BYTES = 30 * 1024 * 1024
MAX_MEDIA_PER_PROPERTY = 30


class PropertyInputError(ValueError):
    """User-facing validation error without exposing server internals."""


def _required(data, field, label, max_length):
    value = (data.get(field) or '').strip()
    if not value:
        raise PropertyInputError(f'{label} is required.')
    if len(value) > max_length:
        raise PropertyInputError(f'{label} is too long (maximum {max_length} characters).')
    return value


def _optional(data, field, label, max_length):
    value = (data.get(field) or '').strip()
    if len(value) > max_length:
        raise PropertyInputError(f'{label} is too long (maximum {max_length} characters).')
    return value


def _optional_date(data, field, label):
    value = (data.get(field) or '').strip()
    if not value:
        return None
    for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise PropertyInputError(f'Enter a valid date for {label.lower()}.')


def _money(data, field, label, must_be_positive=False):
    try:
        amount = Decimal(str(data.get(field) or '').strip())
    except (InvalidOperation, ValueError):
        raise PropertyInputError(f'Enter a valid {label.lower()}.')
    if not amount.is_finite() or amount < 0 or amount >= Decimal('100000000') or (must_be_positive and amount == 0):
        raise PropertyInputError(f'{label} must be a valid positive amount below ₹10 crore.')
    return amount.quantize(Decimal('0.01'))


def _count(data, field):
    try:
        value = int(data.get(field, 0) or 0)
    except (ValueError, TypeError):
        raise PropertyInputError(f'Enter a valid count for {field.replace("_", " ")}.')
    if not 0 <= value <= 100:
        raise PropertyInputError(f'{field.replace("_", " ").title()} must be between 0 and 100.')
    return value


def validate_map_link(value):
    """Allow only genuine HTTPS map links, not arbitrary links supplied by listing authors."""
    value = (value or '').strip()
    if not value:
        return ''
    if len(value) > 500:
        raise PropertyInputError('Map link is too long (maximum 500 characters).')
    try:
        url = urlsplit(value)
        host = (url.hostname or '').lower().rstrip('.')
        allowed = ('google.com', 'google.co.in', 'maps.app.goo.gl', 'goo.gl',
                   'openstreetmap.org', 'maps.apple.com', 'waze.com')
        valid_host = any(host == domain or host.endswith('.' + domain) for domain in allowed)
        if url.scheme != 'https' or not valid_host or url.username or url.password or url.port not in (None, 443):
            raise ValueError('bad link')
    except (ValueError, TypeError):
        raise PropertyInputError('Use a valid HTTPS Google Maps, OpenStreetMap, Apple Maps or Waze link.')
    return value


def validate_property_data(data, *, is_owner=False, existing=None):
    result = {
        'property_name': _required(data, 'property_name', 'Property title', 255),
        'project_name': _optional(data, 'project_name', 'Project name', 255),
        'area': _required(data, 'area', 'Locality / area', 100),
        'location': _required(data, 'location', 'Full address', 255),
        'location_link': validate_map_link(data.get('location_link', '')),
        'price': _money(data, 'price', 'Monthly rent', must_be_positive=True),
        'deposit': _money(data, 'deposit', 'Security deposit'),
        'brokerage': _required(data, 'brokerage', 'Brokerage', 50),
        'available_from': _optional_date(data, 'available_from', 'Available from'),
        'description': _required(data, 'description', 'Property description', 10000),
    }
    for field, choices, default in (
        ('type', Property.PROPERTY_TYPE_CHOICES, 'SEMI'),
        ('building_type', Property.BUILDING_TYPE_CHOICES, 'FLAT'),
        ('parking_type', Property.PARKING_CHOICES, 'NONE'),
    ):
        value = data.get(field, default) or default
        if value not in dict(choices):
            raise PropertyInputError(f'Please select a valid {field.replace("_", " ")}.')
        result[field] = value
    for field in ('property_floor', 'total_floors'):
        val = (data.get(field) or '').strip()
        if len(val) > 50:
            raise PropertyInputError('Floor information is too long.')
        result[field] = val
    # Shared form submits one tenant group; legacy API/admin clients may use checkboxes.
    if 'targeted_tenant' in data:
        combos = {
            'ALL': (True, True, True), 'FAMILY': (True, False, False),
            'BACHELOR_BOYS': (False, True, False), 'BACHELOR_GIRLS': (False, False, True),
            'BACHELORS': (False, True, True), 'FAMILY_GIRLS': (True, False, True),
            'FAMILY_BOYS': (True, True, False),
        }
        group = data.get('targeted_tenant', '')
        if group not in combos:
            raise PropertyInputError('Please select a valid preferred tenant category.')
    for field in COUNT_FIELDS:
        result[field] = _count(data, field)
    for field in BOOLEAN_FIELDS:
        result[field] = data.get(field) in ('on', 'true', '1', 'yes')
    if 'targeted_tenant' in data:
        result['suitable_for_family'], result['suitable_for_bachelors_boys'], result['suitable_for_bachelors_girls'] = combos[data['targeted_tenant']]
    if not any(result[field] for field in BOOLEAN_FIELDS[:3]):
        raise PropertyInputError('Choose at least one preferred tenant category.')
    if is_owner:
        role = data.get('poster_role', '')
        if role not in ('OWNER', 'AGENT'):
            raise PropertyInputError('Select Property Owner or Real Estate Agent.')
        result['poster_role'] = role
    else:
        role = data.get('poster_role', '')
        if role and role not in ('OWNER', 'AGENT'):
            raise PropertyInputError('Select a valid poster role.')
        result['poster_role'] = role or (existing.poster_role if existing is not None else '')
    return result


def validate_media(files, existing_count=0):
    files = list(files)
    if existing_count + len(files) > MAX_MEDIA_PER_PROPERTY:
        raise PropertyInputError(f'You can upload at most {MAX_MEDIA_PER_PROPERTY} photos/videos per property.')
    for f in files:
        ext = Path(f.name).suffix.lower()
        content_type = (getattr(f, 'content_type', '') or '').lower()
        if ext in IMAGE_EXTENSIONS and content_type.startswith('image/'):
            kind = 'IMAGE'
        elif ext in VIDEO_EXTENSIONS and content_type.startswith('video/'):
            kind = 'VIDEO'
        else:
            raise PropertyInputError('Only JPG, PNG, WebP, GIF, AVIF, MP4, WebM, and MOV files are supported.')
        if f.size > MAX_FILE_BYTES:
            raise PropertyInputError(f'{f.name} exceeds the 30 MB file limit.')
        if f.size == 0:
            raise PropertyInputError('Empty media files cannot be uploaded.')
        yield f, kind


@transaction.atomic
def validate_favorite_photo(photo):
    if photo is None:
        return None
    ext = Path(photo.name).suffix.lower()
    content_type = (getattr(photo, 'content_type', '') or '').lower()
    if ext not in IMAGE_EXTENSIONS or not content_type.startswith('image/'):
        raise PropertyInputError('Favorite Photo must be a valid JPG, PNG, WebP, GIF, or AVIF image.')
    if photo.size > MAX_FILE_BYTES:
        raise PropertyInputError('Favorite Photo exceeds the 30 MB file limit.')
    if photo.size == 0:
        raise PropertyInputError('Empty Favorite Photo cannot be uploaded.')
    return photo


def save_listing(data, files, *, existing=None, user=None, owner_profile=None, is_owner=False, favorite_photo=None):
    """Validate before writing, then save metadata and media in one DB transaction."""
    updates = validate_property_data(data, is_owner=is_owner, existing=existing)
    media = list(validate_media(files, existing.media.count() if existing else 0))
    fav_photo = validate_favorite_photo(favorite_photo)
    if existing is None:
        prop = Property(**updates)
        if is_owner:
            prop.posted_by = user
    else:
        prop = existing
        for field, value in updates.items():
            setattr(prop, field, value)
    if is_owner and prop.posted_by_id is None:
        prop.posted_by = user
    # Owner submissions always require fresh approval; admins can publish directly.
    if is_owner:
        prop.review_status = 'PENDING'
        prop.reviewed_at = None
        prop.reviewed_by = None
    elif existing is None:
        prop.review_status = 'APPROVED'
    if data.get('remove_favorite_photo') == '1' and fav_photo is None:
        if prop.favorite_photo:
            prop.favorite_photo.delete(save=False)
        prop.favorite_photo = None
    elif fav_photo is not None:
        if prop.favorite_photo:
            prop.favorite_photo.delete(save=False)
        prop.favorite_photo = fav_photo
    prop.full_clean(exclude=['posted_by', 'reel_video', 'reel_pid', 'favorite_photo'])
    prop.save()
    if prop.area:
        Area.objects.get_or_create(name=prop.area)
    if is_owner and owner_profile is not None:
        owner_profile.properties.add(prop)
    poster_media_id = str(data.get('poster_media_id', '')).strip()
    if poster_media_id.isdigit() and existing is not None:
        target_media = prop.media.filter(pk=int(poster_media_id)).first()
        if target_media:
            PropertyMedia.objects.filter(property=prop, is_poster=True).exclude(pk=target_media.pk).update(is_poster=False)
            if not target_media.is_poster:
                target_media.is_poster = True
                target_media.save(update_fields=['is_poster'])
    poster_index = str(data.get('poster_index', ''))
    # Changing the cover should not remove an existing cover until new media has been accepted.
    if media:
        use_cover = poster_index.isdigit() and int(poster_index) < len(media)
        if use_cover:
            PropertyMedia.objects.filter(property=prop, is_poster=True).update(is_poster=False)
        has_cover = prop.media.filter(is_poster=True).exists()
        for i, (file, kind) in enumerate(media):
            PropertyMedia.objects.create(
                property=prop, file=file, media_type=kind,
                is_poster=(i == int(poster_index)) if use_cover else (i == 0 and not has_cover),
            )
        if prop.reel_video:
            # The old file may still exist in storage; the worker can regenerate it on demand.
            prop.reel_video = None
        prop.reel_status = 'NOT_GENERATED'
        prop.reel_pid = None
        prop.save(update_fields=['reel_video', 'reel_status', 'reel_pid'])
    return prop


def reset_media_status(prop):
    """Keep the reel indicator consistent after deleting an asset."""
    prop.reel_video = None
    prop.reel_pid = None
    prop.reel_status = 'NOT_GENERATED' if prop.media.exists() else 'NO_MEDIA'
    prop.save(update_fields=['reel_video', 'reel_status', 'reel_pid'])
