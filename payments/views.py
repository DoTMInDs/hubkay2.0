from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
from django.utils import timezone
from django.db import transaction
import json
import logging
import hashlib
import hmac

import requests
from .models import Payment, PaymentWebhook
from core.models import Order

logger = logging.getLogger(__name__)

# Paystack API configuration
PAYSTACK_BASE_URL = "https://api.paystack.co"
PAYSTACK_SECRET_KEY = settings.PAYSTACK_SECRET_KEY

@login_required
def initialize_payment(request, order_id):
    """Initialize Paystack payment for an order"""
    try:
        order = get_object_or_404(Order, id=order_id, buyer=request.user)
        
        # Check if order is in cart status
        if order.status != 'cart':
            messages.error(request, "Invalid order status for payment.")
            return redirect('cart_view')
        
        # Calculate total amount (including delivery fee if applicable)
        total_amount = order.total_price
        if total_amount < 150:  # Add delivery fee for orders under GHS 150
            total_amount += 15
        
        # Create payment record
        payment = Payment.objects.create(
            order=order,
            amount=total_amount,
            payment_method='paystack',
            paystack_customer_email=request.user.email,
            paystack_customer_phone=getattr(request.user.profile, 'phone_number', '')
        )
        
        # Initialize Paystack transaction
        try:
            transaction_data = {
                'amount': int(total_amount * 100),  # Convert to kobo (smallest currency unit)
                'email': request.user.email,
                'reference': f"ORDER_{order.id}_{payment.id}",
                'callback_url': request.build_absolute_uri('/payments/verify/'),
                'currency': 'GHS',
                'metadata': {
                    'order_id': order.id,
                    'payment_id': payment.id,
                    'customer_name': f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
                }
            }
            
            # Add phone number if available
            if hasattr(request.user, 'profile') and request.user.profile.phone_number:
                transaction_data['phone'] = request.user.profile.phone_number
            
            # Make API call to Paystack
            headers = {
                'Authorization': f'Bearer {PAYSTACK_SECRET_KEY}',
                'Content-Type': 'application/json'
            }
            
            response = requests.post(
                f"{PAYSTACK_BASE_URL}/transaction/initialize",
                json=transaction_data,
                headers=headers
            )
            
            if response.status_code == 200:
                response_data = response.json()
                if response_data['status']:
                    # Update payment with Paystack data
                    payment.paystack_reference = response_data['data']['reference']
                    payment.paystack_authorization_url = response_data['data']['authorization_url']
                    payment.paystack_access_code = response_data['data']['access_code']
                    payment.save()
                    
                    # Redirect to Paystack payment page
                    return redirect(response_data['data']['authorization_url'])
                else:
                    payment.mark_as_failed("Failed to initialize payment")
                    messages.error(request, "Unable to initialize payment. Please try again.")
                    return redirect('checkout_view')
            else:
                payment.mark_as_failed(f"API Error: {response.status_code}")
                messages.error(request, "Unable to initialize payment. Please try again.")
                return redirect('checkout_view')
                
        except Exception as e:
            logger.error(f"Paystack initialization error: {str(e)}")
            payment.mark_as_failed(f"Initialization error: {str(e)}")
            messages.error(request, "Payment initialization failed. Please try again.")
            return redirect('checkout_view')
            
    except Exception as e:
        logger.error(f"Payment initialization error: {str(e)}")
        messages.error(request, "An error occurred while processing your payment.")
        return redirect('cart_view')

@login_required
def verify_payment(request):
    """Verify Paystack payment after redirect"""
    reference = request.GET.get('reference')
    trxref = request.GET.get('trxref')
    
    if not reference or reference != trxref:
        messages.error(request, "Invalid payment reference.")
        return redirect('cart_view')
    
    try:
        payment = get_object_or_404(Payment, paystack_reference=reference)
        
        # Verify payment with Paystack
        headers = {
            'Authorization': f'Bearer {PAYSTACK_SECRET_KEY}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(
            f"{PAYSTACK_BASE_URL}/transaction/verify/{reference}",
            headers=headers
        )
        
        if response.status_code == 200:
            response_data = response.json()
            if response_data['status'] and response_data['data']['status'] == 'success':
                with transaction.atomic():
                    # Mark payment as successful
                    payment.mark_as_successful()
                    
                    # Update order status
                    payment.order.status = 'ordered'
                    payment.order.save()
                    
                    messages.success(request, "Payment successful! Your order has been placed.")
                    return redirect('order_confirmation')
            else:
                payment.mark_as_failed("Payment verification failed")
                messages.error(request, "Payment verification failed. Please try again.")
                return redirect('checkout_view')
        else:
            payment.mark_as_failed("Payment verification failed")
            messages.error(request, "Payment verification failed. Please try again.")
            return redirect('checkout_view')
            
    except Exception as e:
        logger.error(f"Payment verification error: {str(e)}")
        messages.error(request, "Payment verification failed. Please contact support.")
        return redirect('cart_view')

def verify_paystack_signature(request):
    secret = settings.PAYSTACK_SECRET_KEY.encode()
    signature = request.headers.get('X-Paystack-Signature')
    computed = hmac.new(secret, request.body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(computed, signature)

@csrf_exempt
@require_POST
def paystack_webhook(request):
    if not verify_paystack_signature(request):
        return HttpResponse(status=400)
    try:
        # Verify webhook signature (now implemented)
        payload = json.loads(request.body)
        event_type = payload.get('event')
        data = payload.get('data', {})
        
        # Store webhook for audit
        webhook = PaymentWebhook.objects.create(
            event_type=event_type,
            paystack_reference=data.get('reference', ''),
            data=payload
        )
        
        if event_type == 'charge.success':
            # Handle successful payment
            reference = data.get('reference')
            try:
                payment = Payment.objects.get(paystack_reference=reference)
                
                if payment.status == 'pending':
                    with transaction.atomic():
                        payment.mark_as_successful()
                        payment.order.status = 'ordered'
                        payment.order.save()
                        
                        webhook.processed = True
                        webhook.save()
                        
                        logger.info(f"Payment {reference} processed successfully via webhook")
                
            except Payment.DoesNotExist:
                logger.error(f"Payment with reference {reference} not found")
                webhook.processed = True
                webhook.save()
        
        elif event_type == 'charge.failed':
            # Handle failed payment
            reference = data.get('reference')
            try:
                payment = Payment.objects.get(paystack_reference=reference)
                payment.mark_as_failed("Payment failed via webhook")
                webhook.processed = True
                webhook.save()
                
                logger.info(f"Payment {reference} marked as failed via webhook")
                
            except Payment.DoesNotExist:
                logger.error(f"Payment with reference {reference} not found")
                webhook.processed = True
                webhook.save()
        
        return HttpResponse(status=200)
        
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        return HttpResponse(status=500)

@login_required
def payment_status(request, payment_id):
    """Check payment status"""
    payment = get_object_or_404(Payment, id=payment_id, order__buyer=request.user)
    
    return JsonResponse({
        'status': payment.status,
        'is_successful': payment.is_successful,
        'is_pending': payment.is_pending,
        'is_failed': payment.is_failed,
        'amount': str(payment.amount),
        'currency': payment.currency,
        'transaction_date': payment.transaction_date.isoformat(),
        'completed_date': payment.completed_date.isoformat() if payment.completed_date else None,
        'error_message': payment.error_message
    })

@login_required
def payment_history(request):
    """View payment history for the user"""
    payments = Payment.objects.filter(
        order__buyer=request.user
    ).select_related('order').order_by('-transaction_date')
    
    # Calculate total amount from all payments
    total_amount = sum(payment.amount for payment in payments)
    
    # Calculate statistics
    successful_payments_count = payments.filter(status='success').count()
    pending_payments_count = payments.filter(status='pending').count()
    failed_payments_count = payments.filter(status='failed').count()
    
    return render(request, 'payments/payment_history.html', {
        'payments': payments,
        'total_amount': total_amount,
        'successful_payments_count': successful_payments_count,
        'pending_payments_count': pending_payments_count,
        'failed_payments_count': failed_payments_count,
    })

@login_required
def payment_processing(request):
    """View payment processing status and overview"""
    # Get payment statistics for the user
    user_payments = Payment.objects.filter(order__buyer=request.user)
    
    pending_payments_count = user_payments.filter(status='pending').count()
    completed_payments_count = user_payments.filter(status='completed').count()
    failed_payments_count = user_payments.filter(status='failed').count()
    
    # Get recent payments
    recent_payments = user_payments.select_related('order').order_by('-transaction_date')[:5]
    
    # Check if user has any pending or completed payments
    has_pending_payments = pending_payments_count > 0
    has_completed_payments = completed_payments_count > 0
    
    return render(request, 'payments/payment_processing.html', {
        'pending_payments_count': pending_payments_count,
        'completed_payments_count': completed_payments_count,
        'failed_payments_count': failed_payments_count,
        'recent_payments': recent_payments,
        'has_pending_payments': has_pending_payments,
        'has_completed_payments': has_completed_payments,
    })
