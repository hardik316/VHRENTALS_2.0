from django.db import models

class Property(models.Model):
    """
    Model representing real estate rental properties.
    Includes support for multi-selection tenant types, structured amenities,
    and background worker tracking status.
    """
    PROPERTY_TYPE_CHOICES = [
        ('FULL', 'Full Furnished'),
        ('SEMI', 'Semi Furnished'),
        ('UNFURNISHED', 'Unfurnished'),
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

    # --- CORE DETAILS ---
    property_name = models.CharField(max_length=255)
    area = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    type = models.CharField(max_length=20, choices=PROPERTY_TYPE_CHOICES)

    price = models.DecimalField(max_digits=10, decimal_places=2)
    deposit = models.DecimalField(max_digits=10, decimal_places=2)
    brokerage = models.CharField(max_length=50)
    description = models.TextField()

    # --- Tenant Suitability Selection ---
    suitable_for_family = models.BooleanField(default=True)
    suitable_for_bachelors_boys = models.BooleanField(default=True)
    suitable_for_bachelors_girls = models.BooleanField(default=True)

    # --- Structural Details ---
    has_lift = models.BooleanField(default=False)
    property_floor = models.CharField(max_length=50, blank=True, default="", help_text="e.g. 3rd Floor")
    total_floors = models.CharField(max_length=50, blank=True, default="", help_text="e.g. 5 Floors")
    parking_type = models.CharField(max_length=30, choices=PARKING_CHOICES, default='NONE')

    # --- Furnishing Counts ---
    sofa_count = models.IntegerField(default=0)
    wardrobe_count = models.IntegerField(default=0)
    geyser_count = models.IntegerField(default=0)
    ac_count = models.IntegerField(default=0)
    bed_count = models.IntegerField(default=0)

    # --- Additional Appliance Features ---
    has_modular_kitchen = models.BooleanField(default=False)
    has_fridge = models.BooleanField(default=False)
    has_tv = models.BooleanField(default=False)
    has_washing_machine = models.BooleanField(default=False)
    has_wifi = models.BooleanField(default=False)

    # Store automatically generated moviepy MP4 reels
    reel_video = models.FileField( 
        upload_to='reels/',
        blank=True,
        null=True
    )

    # Tracks the background compiler progress state
    reel_status = models.CharField(
        max_length=20,
        choices=REEL_STATUS_CHOICES,
        default='NO_MEDIA'
    )

    # Stores the system PID of the rendering subprocess
    reel_pid = models.IntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def get_tenant_label(self):
        """
        Dynamically generates a premium visual text tag representing
        all suitable tenant match combinations.
        """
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
    """
    Model representing images or videos attached to a Property listing.
    Ensures only a single poster is selected per property.
    """
    MEDIA_TYPE = [
        ('IMAGE', 'Image'),
        ('VIDEO', 'Video'),
    ]

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='media'
    )

    file = models.FileField(upload_to='properties/')
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE)

    is_poster = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.is_poster:
            PropertyMedia.objects.filter(
                property=self.property,
                is_poster=True
            ).exclude(id=self.id).update(is_poster=False)

        super().save(*args, **kwargs)