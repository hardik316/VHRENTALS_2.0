from django.db import models
from django.contrib.auth.models import User


class Area(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


class Property(models.Model):
    PROPERTY_TYPE_CHOICES = [
        ('FULL', 'Full Furnished'),
        ('SEMI', 'Semi Furnished'),
        ('KITCHEN_FIXED', 'Kitchen Fixed'),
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

    is_active = models.BooleanField(default=True, db_index=True)
    property_name = models.CharField(max_length=255)
    project_name = models.CharField(max_length=255, blank=True, default="")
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
    available_from = models.DateField(null=True, blank=True)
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
    has_gas_line = models.BooleanField(default=False)
    favorite_photo = models.ImageField(upload_to='properties/favorites/', blank=True, null=True)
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

    def get_amenity_count(self):
        count = 0
        for val in (self.ac_count, self.bed_count, self.sofa_count, self.wardrobe_count, self.geyser_count):
            if val and val > 0:
                count += 1
        for flag in (self.has_gas_line, self.has_lift, self.has_modular_kitchen, self.has_fridge, self.has_tv, self.has_washing_machine, self.has_wifi):
            if flag:
                count += 1
        return count

    def get_share_photo_url(self):
        if self.favorite_photo:
            try:
                return self.favorite_photo.url
            except ValueError:
                pass
        first_img = self.media.filter(media_type='IMAGE').first()
        if first_img:
            try:
                return first_img.file.url
            except ValueError:
                pass
        return ''

    def get_amenities_text(self):
        items = []
        if self.property_floor or self.total_floors:
            items.append(f"Floor: {self.property_floor or '-'}/{self.total_floors or '-'}")
        if self.parking_type and self.parking_type != 'NONE':
            items.append(f"Parking: {self.get_parking_type_display()}")
        if self.ac_count:
            items.append(f"AC: {self.ac_count}")
        if self.bed_count:
            items.append(f"Beds: {self.bed_count}")
        if self.sofa_count:
            items.append(f"Sofa: {self.sofa_count}")
        if self.wardrobe_count:
            items.append(f"Wardrobe: {self.wardrobe_count}")
        if self.geyser_count:
            items.append(f"Geyser: {self.geyser_count}")
        if self.has_lift:
            items.append("Lift")
        if self.has_modular_kitchen:
            items.append("Modular Kitchen")
        if self.has_fridge:
            items.append("Fridge")
        if self.has_tv:
            items.append("TV")
        if self.has_washing_machine:
            items.append("Washing M/C")
        if self.has_wifi:
            items.append("Wi-Fi")
        if self.has_gas_line:
            items.append("Gas Line")
        return ", ".join(items) if items else "-"

    def __str__(self):
        return self.property_name


class PropertyMedia(models.Model):
    class Meta:
        ordering = ('id',)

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
    FURNISHING = [('FULL', 'Full Furnished'), ('SEMI', 'Semi Furnished'), ('KITCHEN_FIXED', 'Kitchen Fixed'), ('UNFURNISHED', 'Unfurnished')]
    BHK_CHOICES = [
        ('1ROOM', '1 Room'),
        ('1', '1 BHK'),
        ('1.5', '1.5 BHK'),
        ('2', '2 BHK'),
        ('2.5', '2.5 BHK'),
        ('3', '3 BHK'),
        ('4', '4 BHK'),
    ]
    SOURCE_CHOICES = [
        ('INSTA', 'Instagram'),
        ('FACEBOOK', 'Facebook'),
        ('99ACRES', '99acres'),
        ('OTHER', 'Other'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='customer_profile')
    is_active = models.BooleanField(default=True, db_index=True)
    name = models.CharField(max_length=100, blank=True, default="")
    phone = models.CharField(max_length=20)
    area = models.CharField(max_length=255, blank=True, default="")
    areas = models.ManyToManyField(Area, related_name='customers', blank=True)
    tenant_type = models.CharField(max_length=20, choices=TENANT_TYPES, blank=True, default="")
    bhk = models.CharField(max_length=50, blank=True, default="")
    budget = models.CharField(max_length=100, blank=True, default="")
    person_count = models.IntegerField(default=0)
    furnishing_type = models.CharField(max_length=20, choices=FURNISHING, blank=True, default="")
    customer_detail = models.TextField(blank=True, default="")
    possession_date = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, blank=True, default="")
    liked_properties = models.ManyToManyField(Property, related_name='liked_by_customers', blank=True)
    last_contact_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_area_names(self):
        m2m_names = list(self.areas.values_list('name', flat=True))
        if m2m_names:
            return m2m_names
        if self.area:
            return [a.strip() for a in self.area.split(',') if a.strip()]
        return []

    def get_area_display(self):
        names = self.get_area_names()
        return ', '.join(names) if names else '-'

    def get_bhk_labels(self):
        if not self.bhk:
            return '-'
        mapping = dict(self.BHK_CHOICES)
        parts = [p.strip() for p in self.bhk.split(',') if p.strip()]
        return ', '.join(mapping.get(p, p) for p in parts)

    def __str__(self):
        return self.name or self.phone


class Owner(models.Model):
    BHK_CHOICES = [
        ('1ROOM', '1 Room'),
        ('1', '1 BHK'),
        ('1.5', '1.5 BHK'),
        ('2', '2 BHK'),
        ('2.5', '2.5 BHK'),
        ('3', '3 BHK'),
        ('4', '4 BHK'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='owner_profile')
    is_active = models.BooleanField(default=True, db_index=True)
    name = models.CharField(max_length=100, blank=True, default="")
    phone = models.CharField(max_length=20)
    address = models.CharField(max_length=255, blank=True, default="")
    project_name = models.CharField(max_length=255, blank=True, default="")
    location_link = models.URLField(max_length=500, blank=True, default="")
    bhk_type = models.CharField(max_length=10, choices=BHK_CHOICES, blank=True, default="")
    description = models.TextField(blank=True, default="")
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