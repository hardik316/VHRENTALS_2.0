from django.contrib import admin
from .models import Area, Customer, Owner, Property, PropertyMedia, FavoriteProperty

admin.site.register(Area)
admin.site.register(Property)
admin.site.register(PropertyMedia)
admin.site.register(Customer)
admin.site.register(Owner)
admin.site.register(FavoriteProperty)