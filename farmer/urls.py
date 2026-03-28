from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_request, name='login_request'),
    path('confirm/', views.enter_otp, name='enter_otp'),
    path('request/', views.request_otp, name='request_otp'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('flogout/', views.logout_view, name='logout_view'),
    path('update-address/', views.update_address, name='update_address'),
    path('profile/', views.profile, name='profile'),
      path('rent/', views.equipment_for_rent, name='equipment_for_rent'),

    path('equipments/rent/', views.equipment_for_rent, name='equipment_for_rent'),
    path('equipments/<int:pk>/', views.equipment_detail, name='equipment_detail'),

path('request-equipment/<int:equipment_id>/<str:request_type>/', views.request_equipment, name='request_equipment'),
    path('payment-success/<int:request_id>/', views.payment_success, name='payment_success'),
    path('receipt/deposit/<int:request_id>/', views.download_deposit_receipt, name='download_deposit_receipt'),
    path('pay-deposit/<int:request_id>/', views.pay_deposit, name='pay_deposit'),
    path('payment-failed/<int:request_id>/', views.payment_failed, name='payment_failed'),
     path('notifications/', views.all_notifications_view, name='all_notifications'),
    path('notifications/mark/<int:pk>/', views.mark_notification_as_read, name='mark_notification_as_read'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('mark-notification-popup-shown/<int:notification_id>/', views.mark_notification_popup_shown, name='mark_notification_popup_shown'),
    path('check-new-notifications/', views.check_new_notifications, name='check_new_notifications'),
    path('notifications/clear-all/', views.clear_all_notifications, name='clear_all_notifications'),
    path('my-rentals/', views.my_rentals, name='my_rentals'),
    # Purchase payment flow
    path('food-products/purchase/', views.food_products_purchase, name='food_products_purchase'),
    path('food-products/checkout/<int:product_id>/', views.food_product_checkout, name='food_product_checkout'),
    path('food-products/payment-process/', views.food_payment_process, name='food_payment_process'),
    path('food-products/payment-success/', views.food_payment_success, name='food_payment_success'),
    path('food-products/receipt/<int:payment_id>/', views.download_food_receipt, name='download_food_receipt'),
    path('my-purchases/', views.my_purchases, name='my_purchases'),

]
