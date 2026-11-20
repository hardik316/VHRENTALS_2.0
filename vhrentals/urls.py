from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from VH_rentals import views as vh_views

handler404 = 'VH_rentals.views.custom_404'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('VH_rentals.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

urlpatterns += [
    re_path(r'^.*$', vh_views.custom_404),
]