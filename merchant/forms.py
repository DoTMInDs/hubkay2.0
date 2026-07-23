from django import forms
from django.core.validators import RegexValidator
from .models import Seller
from django.utils.translation import gettext_lazy as _

class SellerProfileForm(forms.ModelForm):
    class Meta:
        model = Seller
        fields = [
            "store_name",
            "logo",
            "business_phone", 
            "payment_method",
            "business_address", 
            "location", 
            "region", 
            "bio",
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'business_address': forms.Textarea(attrs={'rows': 3}),
        }
        labels = {
            'region': _('Business Region'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add phone validation
        self.fields['business_phone'].validators.append(
            RegexValidator(
                r'^\+?1?\d{9,15}$',
                "Enter a valid phone number"
            )
        )

    def clean_business_phone(self):
        phone = self.cleaned_data['business_phone']
        if Seller.objects.exclude(pk=self.instance.pk).filter(business_phone=phone).exists():
            raise forms.ValidationError("This phone number is already registered")
        return phone