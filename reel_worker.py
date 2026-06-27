import os
import sys
import django
import time
import re

# 1. Traverse upwards from this script to locate manage.py and project root directory
current_dir = os.path.dirname(os.path.abspath(__file__))
base_dir = current_dir
manage_py_path = None

for _ in range(4):
    test_path = os.path.join(base_dir, 'manage.py')
    if os.path.exists(test_path):
        manage_py_path = test_path
        break
    base_dir = os.path.dirname(base_dir)

if manage_py_path:
    # Add the project root folder (containing manage.py) to sys.path
    project_root = os.path.dirname(manage_py_path)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    print(f"[WORKER] Found project root containing manage.py at: {project_root}")
else:
    project_root = current_dir
    parent_dir = os.path.dirname(current_dir)
    sys.path.insert(0, current_dir)
    sys.path.insert(0, parent_dir)
    print(f"[WORKER WARNING] manage.py not found. Using fallbacks: {current_dir} and {parent_dir}")

# 2. Extract the exact DJANGO_SETTINGS_MODULE value directly from manage.py
settings_module = None
if manage_py_path and os.path.exists(manage_py_path):
    try:
        with open(manage_py_path, 'r', encoding='utf-8') as f:
            content = f.read()
            match = re.search(r"DJANGO_SETTINGS_MODULE',\s*'([^']+)'", content)
            if match:
                settings_module = match.group(1)
                print(f"[WORKER] Auto-detected settings module: {settings_module}")
    except Exception as e:
        print(f"[WORKER] Error reading manage.py: {e}")

if not settings_module:
    # Search project root directory for directories containing settings.py
    possible_folders = []
    if os.path.exists(project_root):
        possible_folders = [
            f for f in os.listdir(project_root)
            if os.path.isdir(os.path.join(project_root, f)) and os.path.exists(os.path.join(project_root, f, 'settings.py'))
        ]
    if possible_folders:
        settings_module = f"{possible_folders[0]}.settings"
        print(f"[WORKER] Auto-detected settings directory folder: {settings_module}")
    else:
        # Standard fallback setting name
        settings_module = 'vhrentals.settings'
        print(f"[WORKER] No settings folder resolved. Defaulting to: {settings_module}")

# Configure Django environment parameters
os.environ.setdefault('DJANGO_SETTINGS_MODULE', settings_module)
django.setup()

try:
    from django.apps import apps
    Property = None
    for model in apps.get_models():
        if model.__name__ == 'Property':
            Property = model
            break
            
    if not Property:
        raise ImportError("Property model was not found in installed apps registry.")
        
    print(f"[WORKER] successfully connected to Property model (App: {Property._meta.app_label})")
except Exception as e:
    print(f"[WORKER FATAL] Initialization failed: {e}")
    sys.exit(1)

# Import the background compilation function
try:
    from django.utils.module_loading import import_string
    app_label = Property._meta.app_label
    generate_property_reel = import_string(f"{app_label}.utils.reel_generator.generate_property_reel")
    print(f"[WORKER] generate_property_reel function loaded.")
except Exception as e:
    print(f"[WORKER FATAL] Failed to import compilation function: {e}")
    sys.exit(1)

print("\n=======================================================")
print("[WORKER] Sequential Database-Driven Reel Compiler Active")
print("[WORKER] Polling queue for properties with state: 'QUEUED'")
print("=======================================================\n")

while True:
    try:
        # Pick up oldest queued item
        queued_property = Property.objects.filter(reel_status='QUEUED').order_by('id').first()
        
        if queued_property:
            print(f"[WORKER] Processing property: ID {queued_property.id} ({queued_property.property_name})")
            
            # Transition state to PROCESSING immediately to prevent double processing
            queued_property.reel_status = 'PROCESSING'
            queued_property.save(update_fields=['reel_status'])
            
            start_time = time.time()
            try:
                generate_property_reel(queued_property)
                duration = time.time() - start_time
                print(f"[WORKER SUCCESS] Compiled video reel in {duration:.2f} seconds.")
            except Exception as compile_err:
                print(f"[WORKER ERROR] Render failed on ID {queued_property.id}: {compile_err}")
                queued_property.reel_status = 'NOT_GENERATED'
                queued_property.save(update_fields=['reel_status'])
                
        # Lower CPU consumption with interval sleeps
        time.sleep(2)
        
    except KeyboardInterrupt:
        print("[WORKER] Shutting down daemon process gracefully.")
        break
    except Exception as system_loop_err:
        print(f"[WORKER SYSTEM FAILURE] Exception in loop: {system_loop_err}")
        time.sleep(5)