from moviepy.editor import (
    ImageClip, 
    VideoFileClip, 
    ColorClip, 
    CompositeVideoClip, 
    AudioFileClip
)
from moviepy.audio.fx.all import audio_loop
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import os
import sys
import time

WIDTH = 720
HEIGHT = 1280

def get_bold_font(fontsize):
    """
    Scans common system paths for a bold Sans-Serif font to match the reference look.
    """
    common_fonts = [
        "arialbd.ttf", 
        "Arial Bold.ttf", 
        "LiberationSans-Bold.ttf", 
        "DejaVuSans-Bold.ttf", 
        "Helvetica-Bold.ttf"
    ]
    for font_name in common_fonts:
        try:
            return ImageFont.truetype(font_name, fontsize)
        except IOError:
            continue
    return ImageFont.load_default()


def create_capsule_line(text, fontsize, padding_x=28, padding_y=14):
    """
    Creates a single PIL image containing one line of white text centered inside
    its own individual solid-black pill box (capsule) with rounded corners.
    """
    font = get_bold_font(fontsize)
    
    # Calculate text dimensions dynamically
    dummy_img = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    dummy_draw = ImageDraw.Draw(dummy_img)
    try:
        bbox = dummy_draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        y_offset = bbox[1]
    except Exception:
        text_w = len(text) * (fontsize * 0.5)
        text_h = fontsize
        y_offset = 0
    
    box_w = int(text_w + (padding_x * 2))
    box_h = int(text_h + (padding_y * 2))
    
    capsule_img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(capsule_img)
    
    draw.rounded_rectangle(
        [0, 0, box_w, box_h],
        radius=16,
        fill=(0, 0, 0, 255)
    )
    
    text_x = padding_x
    text_y = padding_y - y_offset
    draw.text((text_x, text_y), text, font=font, fill=(255, 255, 255, 255))
    
    return capsule_img


def create_intro_title_image():
    """
    Renders the clean, unboxed 'VH RENTALS' header for the first second of the reel.
    """
    img = Image.new("RGBA", (WIDTH, 150), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = get_bold_font(48)
    
    text = "VH RENTALS 🏠"
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
    except Exception:
        text_w = len(text) * 24
        
    x = (WIDTH - text_w) // 2
    draw.text((x, 30), text, font=font, fill=(255, 255, 255, 255))
    
    return np.array(img)


def create_full_capsule_overlay(property_obj):
    """
    Assembles multiple dynamic capsule blocks vertically to form the complete
    Instagram-style marketing overlay shown in image_e67bd8.jpg.
    """
    try:
        price_val = int(float(property_obj.price))
        if price_val >= 1000:
            price_text = f"{price_val // 1000}k / per month"
        else:
            price_text = f"₹ {price_val} / per month"
    except Exception:
        price_text = f"₹ {property_obj.price} / per month"

    lines_data = [
        {"text": "VH RENTALS 🏠", "size": 34},
        {"text": f"{property_obj.property_name.upper()}", "size": 32},
        {"text": price_text, "size": 28},
        {"text": "WhatsApp on :- 9825154001", "size": 28}
    ]
    
    capsule_images = [create_capsule_line(line["text"], line["size"]) for line in lines_data]
    line_gap = 12
    total_height = sum(img.height for img in capsule_images) + (line_gap * (len(capsule_images) - 1))
    
    composite_img = Image.new("RGBA", (WIDTH, total_height + 40), (0, 0, 0, 0))
    
    current_y = 20
    for img in capsule_images:
        x_offset = (WIDTH - img.width) // 2
        composite_img.paste(img, (x_offset, current_y), img)
        current_y += img.height + line_gap
        
    return np.array(composite_img)


def generate_property_reel(property_obj):
    """
    Compiles property media assets with overlapping crossfades,
    synchronized text layers, and auto-looping background audio.
    """
    media_items = property_obj.media.all()
    if not media_items.exists():
        return None

    base_clips = []
    clip_dur = 3.0
    overlap = 0.6

    for media in media_items:
        if not media.file or not os.path.exists(media.file.path):
            continue
            
        path = media.file.path
        ext = os.path.splitext(path)[1].lower()

        if ext in [".jpg", ".jpeg", ".png", ".webp"]:
            img_clip = ImageClip(path)
            w, h = img_clip.size
            scale_factor = min(WIDTH / w, HEIGHT / h)
            
            clip = (
                img_clip
                .resize(scale_factor)
                .set_duration(clip_dur)
                .set_position("center")
            )
            duration = clip_dur
        else:
            try:
                video_clip = VideoFileClip(path)
                w, h = video_clip.size
                scale_factor = min(WIDTH / w, HEIGHT / h)
                
                clip = (
                    video_clip
                    .resize(scale_factor)
                    .set_position("center")
                )
                duration = video_clip.duration
            except Exception:
                continue

        bg_backdrop = (
            ColorClip(size=(WIDTH, HEIGHT), color=(15, 23, 42))
            .set_duration(duration)
        )

        assembled_segment = CompositeVideoClip(
            [bg_backdrop, clip],
            size=(WIDTH, HEIGHT)
        )
        base_clips.append(assembled_segment)

    if not base_clips:
        return None

    transition_clips = []
    current_timeline_time = 0.0

    for i, clip in enumerate(base_clips):
        if i > 0:
            current_timeline_time -= overlap
            clip_with_fade = clip.set_start(current_timeline_time).crossfadein(overlap)
        else:
            clip_with_fade = clip.set_start(0.0)
            
        transition_clips.append(clip_with_fade)
        current_timeline_time += clip.duration

    background_track = CompositeVideoClip(transition_clips, size=(WIDTH, HEIGHT))
    total_reel_duration = background_track.duration

    intro_overlay_img = create_intro_title_image()
    full_overlay_img = create_full_capsule_overlay(property_obj)

    intro_text_clip = (
        ImageClip(intro_overlay_img)
        .set_start(0.0)
        .set_duration(1.0)
        .set_position(("center", 180))
    )

    main_text_clip = (
        ImageClip(full_overlay_img)
        .set_start(1.0)
        .set_duration(total_reel_duration - 1.0)
        .crossfadein(0.4)
        .set_position(("center", 180))
    )

    final_video = CompositeVideoClip(
        [
            background_track,
            intro_text_clip,
            main_text_clip
        ],
        size=(WIDTH, HEIGHT)
    ).set_duration(total_reel_duration)

    audio_dirs = [
        "media/audio/reel_bg.mp3",
        "media/audio/bg_music.mp3",
        "media/reel_bg.mp3"
    ]
    soundtrack_clip = None

    for target_path in audio_dirs:
        if os.path.exists(target_path):
            try:
                soundtrack_clip = AudioFileClip(target_path)
                break
            except Exception:
                pass

    if soundtrack_clip is None and os.path.exists("media/audio"):
        for file in os.listdir("media/audio"):
            if file.lower().endswith(".mp3"):
                try:
                    fallback_path = os.path.join("media/audio", file)
                    soundtrack_clip = AudioFileClip(fallback_path)
                    break
                except Exception:
                    continue

    if soundtrack_clip:
        looped_audio = audio_loop(soundtrack_clip, duration=total_reel_duration)
        final_video = final_video.set_audio(looped_audio)

    filename = f"{property_obj.id}_{property_obj.property_name.lower().replace(' ', '_')}.mp4"
    output_dir = "media/reels"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, filename)

    final_video.write_videofile(
        output_path,
        fps=24,
        codec="libx264",
        preset="ultrafast",
        threads=4,
        audio_codec="aac"
    )

    property_obj.reel_video.name = f"reels/{filename}"
    property_obj.reel_status = 'READY'
    property_obj.reel_pid = None
    property_obj.save(update_fields=['reel_video', 'reel_status', 'reel_pid'])

    final_video.close()
    if soundtrack_clip:
        soundtrack_clip.close()
    for c in base_clips:
        c.close()

    return property_obj.reel_video.url

# ================= SEQUENTIAL CLI PORTAL ENTRYPOINT =================

if __name__ == '__main__':
    # Clean Django bootstrap parameters
    import django
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    sys.path.insert(0, parent_dir)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'vhrentals.settings')
    django.setup()
    
    from VH_rentals.models import Property

    if len(sys.argv) > 1:
        pid_arg = int(sys.argv[1])
        try:
            target_prop = Property.objects.get(id=pid_arg)
            
            # SEQUENTIAL FIFO QUEUE LOCK CHECK
            # Wait if another rendering task is currently active
            while True:
                # Refresh status check
                target_prop.refresh_from_db()
                if target_prop.reel_status != 'QUEUED':
                    # Has been stopped/aborted manually by the user
                    print(f"[SUBPROCESS] Task {pid_arg} aborted before starting.")
                    sys.exit(0)
                    
                other_processing = Property.objects.filter(reel_status='PROCESSING').exclude(id=target_prop.id)
                if not other_processing.exists():
                    break
                print(f"[SUBPROCESS {pid_arg}] Queue blocked. Sleeping...")
                time.sleep(3)

            # Move status to PROCESSING safely
            target_prop.reel_status = 'PROCESSING'
            target_prop.save(update_fields=['reel_status'])
            
            generate_property_reel(target_prop)
        except Exception as err:
            print(f"[SUBPROCESS ERROR] Failed compilation {pid_arg}: {err}")
            try:
                target_prop = Property.objects.get(id=pid_arg)
                target_prop.reel_status = 'NOT_GENERATED'
                target_prop.reel_pid = None
                target_prop.save(update_fields=['reel_status', 'reel_pid'])
            except Exception:
                pass