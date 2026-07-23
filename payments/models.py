from django.db import models
from django.conf import settings
from core.models import Order
from django.utils import timezone

class Payment(models.Model):
    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    )
    
    PAYMENT_METHOD_CHOICES = (
        ('paystack', 'Paystack'),
        ('mobile_money', 'Mobile Money'),
        ('cash', 'Cash on Delivery'),
    )
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='GHS')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='paystack')
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    
    # Paystack specific fields
    paystack_reference = models.CharField(max_length=100, blank=True, null=True, unique=True)
    paystack_authorization_url = models.URLField(blank=True, null=True)
    paystack_access_code = models.CharField(max_length=100, blank=True, null=True)
    paystack_authorization_code = models.CharField(max_length=100, blank=True, null=True)
    paystack_customer_code = models.CharField(max_length=100, blank=True, null=True)
    paystack_customer_email = models.EmailField(blank=True, null=True)
    paystack_customer_phone = models.CharField(max_length=20, blank=True, null=True)
    
    # Transaction details
    transaction_date = models.DateTimeField(auto_now_add=True)
    completed_date = models.DateTimeField(blank=True, null=True)
    
    # Error handling
    error_message = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-transaction_date']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
    
    def __str__(self):
        return f"Payment {self.paystack_reference} - {self.order} ({self.status})"
    
    def mark_as_successful(self):
        """Mark payment as successful and update order"""
        self.status = 'success'
        self.completed_date = timezone.now()
        self.save()
        
        # Update order payment status
        self.order.payment_completed = True
        self.order.payment_method = self.payment_method
        self.order.save()
    
    def mark_as_failed(self, error_message=""):
        """Mark payment as failed"""
        self.status = 'failed'
        self.error_message = error_message
        self.save()
    
    def mark_as_cancelled(self):
        """Mark payment as cancelled"""
        self.status = 'cancelled'
        self.save()
    
    @property
    def is_successful(self):
        return self.status == 'success'
    
    @property
    def is_pending(self):
        return self.status == 'pending'
    
    @property
    def is_failed(self):
        return self.status == 'failed'

class PaymentWebhook(models.Model):
    """Model to store Paystack webhook events for debugging and audit"""
    event_type = models.CharField(max_length=100)
    paystack_reference = models.CharField(max_length=100)
    data = models.JSONField()
    received_at = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-received_at']
    
    def __str__(self):
        return f"Webhook {self.event_type} - {self.paystack_reference}"
