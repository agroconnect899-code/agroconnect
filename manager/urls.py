from django.urls import path
from . import views, oauth_views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('dashboard/', views.dashboard_view, name='dashboard_view'),
    path('admin_logout/', views.logout_view, name='admin_logout'),
    path('approve/', views.admin_approval, name='admin_approval'),
    path('approve/<int:equipment_id>/', views.approve_equipment, name='approve_equipment'),
    path('reject/<int:equipment_id>/', views.reject_equipment, name='reject_equipment'),
    path('controll/', views.admin_manage_equipment, name='admin_manage_equipment'),
    path('equipment/<int:equipment_id>/delete/', views.admin_delete_equipment, name='admin_delete_equipment'),
    path('sellers/', views.seller_list, name='seller_list'),
    path('toggle_block/<int:seller_id>/', views.toggle_block, name='toggle_block'),
    path('reset/', views.forgot_reset_view, name='forgot_reset'),
    
    # Food Product Approval
    path('food-approval/', views.admin_food_approval, name='admin_food_approval'),
    path('approve-food/<int:product_id>/', views.approve_food_product, name='approve_food_product'),
    path('reject-food/<int:product_id>/', views.reject_food_product, name='reject_food_product'),


    # Notifications
    path('notifications/', views.admin_notifications, name='admin_notifications'),
    path('notifications/clear/', views.clear_admin_notifications, name='clear_admin_notifications'),
    path('notifications/read/<int:notification_id>/', views.mark_admin_notification_read, name='mark_admin_notification_read'),
    
    # Analytics
    path('profit-analytics/', views.profit_analytics, name='profit_analytics'),

    # Google Calendar OAuth
    
    # Google Calendar OAuth
    path('google-calendar-authorize/', oauth_views.google_calendar_authorize, name='google_calendar_authorize'),
    path('google-calendar-callback/', oauth_views.google_calendar_callback, name='google_calendar_callback'),
    
    # Google Meet Meetings
    path('schedule-meeting/<str:meeting_type>/<int:item_id>/', views.schedule_meeting_view, name='schedule_meeting'),
    path('create-meeting/', views.create_meeting, name='create_meeting'),
    path('meetings/', views.admin_meetings_list, name='admin_meetings'),
    path('cancel-meeting/<int:meeting_id>/', views.cancel_meeting, name='cancel_meeting'),
]