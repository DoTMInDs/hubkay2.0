from django.db import models
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _
from cloudinary.models import CloudinaryField
from django.conf import settings

# Create your models here.
PAYMENT_CHOICES = [
    ('mm', 'MTN Mobile Money'),
    ('airtel', 'AirtelTigo Money'),
    ('telecel', 'Telecel Cash'),
]

class RegionChoices(models.TextChoices):
    GREATER_ACCRA="GA",_("Greater Accra")
    NORTHERN="NR",_("Northern")
    ASHANTI="AS",_("Ashanti")
    CENTRAL="CR",_("Central")
    WESTERN="WR",_("Western")
    VOLTA="VR",_("Volta")
    EASTERN="ER",_("Eastern")
    UPPER_WEST="UW",_("Upper West")
    UPPER_EAST="UE",_("Upper East")
    SAVANNAH="SR",_("Savannah")
    NORTH_EAST="NE",_("North East")
    BONO_EAST="BE",_("Bono East")
    OTI="OR",_("Oti")
    AHAFO="AR",_("Ahafo")
    BONO="BR",_("Bono")
    WESTERN_NORTH="WN",_("Western North")

class Seller(models.Model):
    user = models.OneToOneField( settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='seller',limit_choices_to={'user_type': 'seller'})
    store_name = models.CharField(max_length=255, verbose_name="Business Name")
    business_address = models.CharField(max_length=255)
    business_phone = models.CharField(
        max_length=15,
        validators=[RegexValidator(r'^\+?1?\d{9,15}$', "Enter a valid phone number")]
    )
    logo = CloudinaryField(folder='seller_logo', null=True, blank=True, verbose_name="Business Logo")
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default='mm')
    bio = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    region = models.CharField(max_length=2, choices=RegionChoices.choices, null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    was_rejected = models.BooleanField(default=False, help_text="Track if seller was previously rejected")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Seller"
        verbose_name_plural = "Sellers"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.store_name} (Owner: {self.user.username})"