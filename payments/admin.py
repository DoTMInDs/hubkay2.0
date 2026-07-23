from django.contrib import admin
from .models import Payment, PaymentWebhook

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('paystack_reference', 'order', 'amount', 'currency', 'payment_method', 'status', 'transaction_date')
    list_filter = ('status', 'payment_method', 'currency', 'transaction_date')
    search_fields = ('paystack_reference', 'order__id', 'paystack_customer_email')
    readonly_fields = ('transaction_date', 'completed_date', 'paystack_reference', 'paystack_access_code')
    date_hierarchy = 'transaction_date'
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order', 'amount', 'currency')
        }),
        ('Payment Details', {
            'fields': ('payment_method', 'status', 'error_message')
        }),
        ('Paystack Information', {
            'fields': ('paystack_reference', 'paystack_authorization_url', 'paystack_access_code', 
                      'paystack_authorization_code', 'paystack_customer_code', 'paystack_customer_email', 
                      'paystack_customer_phone'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('transaction_date', 'completed_date'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_successful', 'mark_as_failed']
    
    def mark_as_successful(self, request, queryset):
        for payment in queryset:
            payment.mark_as_successful()
        self.message_user(request, f"{queryset.count()} payment(s) marked as successful.")
    mark_as_successful.short_description = "Mark selected payments as successful"
    
    def mark_as_failed(self, request, queryset):
        for payment in queryset:
            payment.mark_as_failed("Marked as failed by admin")
        self.message_user(request, f"{queryset.count()} payment(s) marked as failed.")
    mark_as_failed.short_description = "Mark selected payments as failed"

@admin.register(PaymentWebhook)
class PaymentWebhookAdmin(admin.ModelAdmin):
    list_display = ('event_type', 'paystack_reference', 'received_at', 'processed')
    list_filter = ('event_type', 'processed', 'received_at')
    search_fields = ('paystack_reference', 'event_type')
    readonly_fields = ('received_at', 'data')
    date_hierarchy = 'received_at'
    
    fieldsets = (
        ('Webhook Information', {
            'fields': ('event_type', 'paystack_reference', 'processed')
        }),
        ('Data', {
            'fields': ('data', 'received_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_processed']
    
    def mark_as_processed(self, request, queryset):
        queryset.update(processed=True)
        self.message_user(request, f"{queryset.count()} webhook(s) marked as processed.")
    mark_as_processed.short_description = "Mark selected webhooks as processed"
