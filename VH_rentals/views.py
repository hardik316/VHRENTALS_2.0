from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

import subprocess
import sys
import os
import signal

from .models import Property, PropertyMedia

# ================= CRITICAL SYSTEM 404 HANDLER =================

def custom_404(request, exception=None):
    """
    Crucial Django 404 fallback handler. Resolves SystemCheckError urls.E008
    by existing in views.py module matching primary routing handler imports.
    """
    return render(request, '404.html', status=404)


# ================= ON-DEMAND PROCESS TRIGGER =================

def generate_reel(request, property_id):
    """
    Launches an independent, threadless system subprocess to handle MoviePy rendering on-demand.
    Enforces a strict check to reject any listings containing video files.
    """
    property_obj = get_object_or_404(Property, id=property_id)

    if not property_obj.media.exists():
        return JsonResponse({
            "status": "failed",
            "message": "Please upload media files to your property listing before generating a reel."
        }, status=400)

    # CRITICAL: Verify if there is any video file uploaded.
    # If yes, block generation and alert the user via JSON response.
    if property_obj.media.filter(media_type='VIDEO').exists():
        return JsonResponse({
            "status": "failed",
            "message": "Video files are not supported. Please upload only images to generate a reel."
        }, status=400)

    # Move status to QUEUED in the DB
    property_obj.reel_status = 'QUEUED'
    property_obj.reel_video = None
    property_obj.save(update_fields=['reel_status', 'reel_video'])

    # Spawn independent background subprocess
    script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'utils', 'reel_generator.py')
    
    proc = subprocess.Popen(
        [sys.executable, script_path, str(property_obj.id)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    # Save the spawned process PID to the database for Stop actions
    property_obj.reel_pid = proc.pid
    property_obj.save(update_fields=['reel_pid'])

    return JsonResponse({
        "status": "success",
        "message": "Property has been added to the sequential compiler queue."
    })


# ================= ON-DEMAND PROCESS TERMINATOR =================

def stop_reel(request, property_id):
    """
    Kills the active MoviePy background process, resets status flags, and frees up the queue.
    """
    property_obj = get_object_or_404(Property, id=property_id)

    if property_obj.reel_status in ['QUEUED', 'PROCESSING']:
        if property_obj.reel_pid:
            try:
                # Send kill signal to process
                os.kill(property_obj.reel_pid, signal.SIGTERM)
                print(f"[SYSTEM] Terminated active video render process PID {property_obj.reel_pid}")
            except Exception as e:
                print(f"[SYSTEM WARNING] Process PID {property_obj.reel_pid} termination failed: {e}")

        # Reset parameters in DB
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


# ================= REAL-TIME STATE SYNC API =================

def check_reel_status(request, property_id):
    """
    Queries the status field from the database directly. Takes <1ms to process.
    """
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
    properties = Property.objects.all().order_by('-id')
    return render(request, 'index.html', {'properties': properties})


def property_detail(request, pk):
    property = get_object_or_404(Property, pk=pk)
    return render(request, 'property_detail.html', {'property': property})


# ================= PRIVATE LISTINGS DASHBOARD =================

def admin_dashboard(request):
    """
    Renders listing directory. Direct DB status reads ensure no lockups.
    """
    properties = Property.objects.prefetch_related('media').all().order_by('-id')
    return render(request, 'dashboard.html', {'properties': properties})


# ================= CREATE OR UPDATE PROPERTIES =================

@csrf_exempt
def save_property(request):
    """
    Saves property information. DOES NOT automatically trigger reel generation.
    It simply transitions the status based on whether media is present.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method.'}, status=400)

    property_id = request.POST.get('property_id')

    # Convert values safely from POST checkboxes and numbers
    property_data = {
        "property_name": request.POST.get('property_name'),
        "area": request.POST.get('area'),
        "location": request.POST.get('location'),
        "price": request.POST.get('price'),
        "deposit": request.POST.get('deposit'),
        "brokerage": request.POST.get('brokerage'),
        "type": request.POST.get('type'),
        "description": request.POST.get('description'),

        # Tenant suitability
        "suitable_for_family": request.POST.get('suitable_for_family') == 'on',
        "suitable_for_bachelors_boys": request.POST.get('suitable_for_bachelors_boys') == 'on',
        "suitable_for_bachelors_girls": request.POST.get('suitable_for_bachelors_girls') == 'on',

        # Structural details
        "has_lift": request.POST.get('has_lift') == 'on',
        "property_floor": request.POST.get('property_floor', ''),
        "total_floors": request.POST.get('total_floors', ''),
        "parking_type": request.POST.get('parking_type', 'NONE'),

        # Appliance Counters
        "sofa_count": int(request.POST.get('sofa_count', 0) or 0),
        "wardrobe_count": int(request.POST.get('wardrobe_count', 0) or 0),
        "geyser_count": int(request.POST.get('geyser_count', 0) or 0),
        "ac_count": int(request.POST.get('ac_count', 0) or 0),
        "bed_count": int(request.POST.get('bed_count', 0) or 0),

        # Extra Features
        "has_modular_kitchen": request.POST.get('has_modular_kitchen') == 'on',
        "has_fridge": request.POST.get('has_fridge') == 'on',
        "has_tv": request.POST.get('has_tv') == 'on',
        "has_washing_machine": request.POST.get('has_washing_machine') == 'on',
        "has_wifi": request.POST.get('has_wifi') == 'on',
    }

    if property_id:
        property_obj = get_object_or_404(Property, id=property_id)

        # Nullify previous output if new images or videos are incoming
        if 'files' in request.FILES and request.FILES.getlist('files'):
            property_obj.reel_video = None

        for key, value in property_data.items():
            setattr(property_obj, key, value)

        property_obj.save()
    else:
        property_obj = Property.objects.create(**property_data)

    # Process media files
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

    # Set status. NEVER set to QUEUED automatically on save.
    if property_obj.media.exists():
        # Keep current reel intact on update unless media is changed.
        # If it was blank, mark it as NOT_GENERATED so user can manually create it.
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


# ================= PROPERTY DELETION =================

def delete_property(request, pk):
    if request.method == 'POST':
        property_obj = get_object_or_404(Property, pk=pk)
        if property_obj.reel_video:
            property_obj.reel_video.delete(save=False)
        property_obj.delete()
    return redirect('admin_dashboard')


# ================= EDIT FORM RETRIEVAL =================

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
            "description": property_obj.description,

            # Tenant Info
            "suitable_for_family": property_obj.suitable_for_family,
            "suitable_for_bachelors_boys": property_obj.suitable_for_bachelors_boys,
            "suitable_for_bachelors_girls": property_obj.suitable_for_bachelors_girls,

            # Structural
            "has_lift": property_obj.has_lift,
            "property_floor": property_obj.property_floor,
            "total_floors": property_obj.total_floors,
            "parking_type": property_obj.parking_type,

            # Appliance Counters
            "sofa_count": property_obj.sofa_count,
            "wardrobe_count": property_obj.wardrobe_count,
            "geyser_count": property_obj.geyser_count,
            "ac_count": property_obj.ac_count,
            "bed_count": property_obj.bed_count,

            # Extra features
            "has_modular_kitchen": property_obj.has_modular_kitchen,
            "has_fridge": property_obj.has_fridge,
            "has_tv": property_obj.has_tv,
            "has_washing_machine": property_obj.has_washing_machine,
            "has_wifi": property_obj.has_wifi,

            "media": media_data
        })

    except Property.DoesNotExist:
        return JsonResponse({"error": "Listing details not found"}, status=404)


# ================= MEDIA REMOVAL =================

@csrf_exempt
def delete_media(request, pk):
    if request.method == 'POST':
        media = get_object_or_404(PropertyMedia, pk=pk)
        if media.file:
            media.file.delete(save=False)
        media.delete()

        # Recalculate status state on modification
        property_obj = media.property
        property_obj.reel_video = None
        
        if property_obj.media.exists():
            property_obj.reel_status = 'NOT_GENERATED'
        else:
            property_obj.reel_status = 'NO_MEDIA'
            
        property_obj.save(update_fields=['reel_video', 'reel_status'])

        return JsonResponse({'status': 'success'})

    return JsonResponse({'status': 'failed'}, status=400)