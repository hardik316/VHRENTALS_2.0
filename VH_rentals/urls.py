from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('vh-agent/', views.vh_agent, name='vh_agent'),
    path('api/properties/search/', views.public_property_search, name='public_property_search'),
    path('property/<int:pk>/', views.property_detail, name='property_detail'),
    path('property/<int:pk>/preview/', views.property_preview, name='property_preview'),
    path('profile/', views.profile_view, name='profile'),
    path('api/areas/add/', views.add_area, name='add_area'),
    path('admn/api/areas/search/', views.search_areas, name='search_areas'),

    # Owner / Agent Portal Routes
    path('owner/', views.owner_index, name='owner_index'),
    path('owner/add/', views.owner_add_property, name='owner_add_property'),
    path('owner/edit/<int:pk>/', views.owner_edit_property, name='owner_edit_property'),
    path('owner/save/', views.owner_save_property, name='owner_save_property'),
    path('owner/delete/<int:pk>/', views.owner_delete_property, name='owner_delete_property'),
    path('owner/media/delete/<int:pk>/', views.owner_delete_media, name='owner_delete_media'),

    # Auth & Favorites Routes
    path('api/auth/login/', views.api_login, name='api_login'),
    path('api/auth/register/', views.api_register, name='api_register'),
    path('api/auth/logout/', views.api_logout, name='api_logout'),
    path('api/favorite/toggle/', views.toggle_favorite, name='toggle_favorite'),
    path('api/auth/profile/update/', views.api_update_profile, name='api_update_profile'),

    # Superuser Admin Portal Auth & Routes
    path('admn/login/', views.admin_login_view, name='admin_login'),
    path('admn/logout/', views.admin_logout_view, name='admin_logout'),
    path('admn/', views.admin_dashboard, name='admin_dashboard'),
    path('admn/property/new/', views.admin_add_property, name='admin_add_property'),
    path('admn/property/<int:pk>/edit/', views.admin_edit_property, name='admin_edit_property'),
    path('admn/property/<int:pk>/toggle-active/', views.toggle_property_active, name='toggle_property_active'),
    path('admn/property/<int:pk>/link-owner/', views.link_property_owner, name='link_property_owner'),
    path('admn/save/', views.save_property, name='save_property'),
    path('admn/review/<int:pk>/', views.review_property, name='review_property'),
    path('admn/delete/<int:pk>/', views.delete_property, name='delete_property'),
    path('admn/get/<int:pk>/', views.get_property, name='get_property'),
    path('admn/media/delete/<int:pk>/', views.delete_media, name='delete_media'),

    # Customer & Owner CRM Routes
    path('admn/customers/', views.customer_dashboard, name='customer_dashboard'),
    path('admn/customers/delete/<int:pk>/', views.delete_customer, name='delete_customer'),
    path('admn/customers/<int:pk>/toggle-active/', views.toggle_customer_active, name='toggle_customer_active'),
    path('admn/customers/<int:pk>/liked-properties/', views.update_customer_liked_properties, name='update_customer_liked_properties'),
    path('admn/customers/demo-csv/', views.customer_demo_csv, name='customer_demo_csv'),
    path('admn/customers/export-csv/', views.export_customers_csv, name='export_customers_csv'),
    path('admn/owners/', views.owner_dashboard, name='owner_dashboard'),
    path('admn/owners/delete/<int:pk>/', views.delete_owner, name='delete_owner'),
    path('admn/owners/<int:pk>/toggle-active/', views.toggle_owner_active, name='toggle_owner_active'),
    path('admn/owners/<int:pk>/properties/', views.update_owner_properties, name='update_owner_properties'),
    path('admn/owners/demo-csv/', views.owner_demo_csv, name='owner_demo_csv'),
    path('admn/owners/export-csv/', views.export_owners_csv, name='export_owners_csv'),

    # Reel Endpoints
    path('generate-reel/<int:property_id>/', views.generate_reel, name='generate_reel'),
    path('stop-reel/<int:property_id>/', views.stop_reel, name='stop_reel'),
    path('check-reel-status/<int:property_id>/', views.check_reel_status, name='check_reel_status'),
]