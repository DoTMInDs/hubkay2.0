from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('initialize/<int:order_id>/', views.initialize_payment, name='initialize_payment'),
    path('verify/', views.verify_payment, name='verify_payment'),
    path('webhook/', views.paystack_webhook, name='paystack_webhook'),
    path('payment/status/<int:payment_id>/', views.payment_status, name='payment_status'),
    path('history/', views.payment_history, name='payment_history'),
    path('payment/processing/', views.payment_processing, name='payment_processing'),
] 