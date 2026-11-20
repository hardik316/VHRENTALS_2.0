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

    REVIEW_CHOICES = [('PENDING', 'Pending Review'), ('APPROVED', 'Approved'), ('REJECTED', 'Rejected')]
    review_status = models.CharField(max_length=10, choices=REVIEW_CHOICES, default='APPROVED', db_index=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='reviewed_rentals')

    property_name = models.CharField(max_length=255)
    area = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    location_link = models.URLField(max_length=500, blank=True, default="", help_text="Optional map link for directions")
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
    class Meta:
        ordering = ('-is_poster', 'id')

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