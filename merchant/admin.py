from django.contrib import admin
from django.contrib import messages
from .models import Seller
from core.utils import send_seller_verification_email

@admin.register(Seller)
class SellerAdmin(admin.ModelAdmin):
    list_display = ('store_name', 'user', 'business_phone', 'region', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'region', 'payment_method', 'created_at')
    search_fields = ('store_name', 'user__username', 'user__email', 'business_phone')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    actions = ['approve_sellers', 'reject_sellers']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'store_name', 'logo')
        }),
        ('Contact Information', {
            'fields': ('business_phone', 'business_address', 'location', 'region')
        }),
        ('Business Details', {
            'fields': ('payment_method', 'bio')
        }),
        ('Status', {
            'fields': ('is_verified',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')
    
    def approve_sellers(self, request, queryset):
        approved_count = 0
        email_sent_count = 0
        
        for seller in queryset:
            if not seller.is_verified:
                seller.is_verified = True
                seller.save()
                approved_count += 1
                
                # Send approval email
                try:
                    send_seller_verification_email(seller.user, seller, is_approved=True)
                    email_sent_count += 1
                except Exception as e:
                    self.message_user(
                        request,
                        f"Failed to send approval email to {seller.user.email}: {e}",
                        level=messages.WARNING
                    )
        
        self.message_user(
            request,
            f"Successfully approved {approved_count} seller(s). {email_sent_count} notification email(s) sent.",
            level=messages.SUCCESS
        )
    
    approve_sellers.short_description = "Approve selected sellers and send notification emails"
    
    def reject_sellers(self, request, queryset):
        rejected_count = 0
        email_sent_count = 0
        
        for seller in queryset:
            if seller.is_verified:
                seller.is_verified = False
                seller.save()
                rejected_count += 1
                
                # Send rejection email
                try:
                    send_seller_verification_email(seller.user, seller, is_approved=False)
                    email_sent_count += 1
                except Exception as e:
                    self.message_user(
                        request,
                        f"Failed to send rejection email to {seller.user.email}: {e}",
                        level=messages.WARNING
                    )
        
        self.message_user(
            request,
            f"Successfully rejected {rejected_count} seller(s). {email_sent_count} notification email(s) sent.",
            level=messages.SUCCESS
        )
    
    reject_sellers.short_description = "Reject selected sellers and send notification emails"
