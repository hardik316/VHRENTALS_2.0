from django.urls import path
from . import views

urlpatterns = [
    # User-facing routes
    path('', views.home, name='home'),
    path('property/<int:pk>/', views.property_detail, name='property_detail'),
    
    # Admin Portal & Dashboard
    path('admn/', views.admin_dashboard, name='admin_dashboard'),
    path('admn/save/', views.save_property, name='save_property'),
    path('admn/delete/<int:pk>/', views.delete_property, name='delete_property'),
    path('admn/get/<int:pk>/', views.get_property, name='get_property'),
    path('admn/media/delete/<int:pk>/', views.delete_media, name='delete_media'),
    
    # Reel Endpoints
    path('generate-reel/<int:property_id>/', views.generate_reel, name='generate_reel'),
    path('stop-reel/<int:property_id>/', views.stop_reel, name='stop_reel'),
    path('check-reel-status/<int:property_id>/', views.check_reel_status, name='check_reel_status'),
]