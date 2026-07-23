from django.contrib.auth.models import User # type: ignore
from django.db.models.signals import post_save,post_delete # type: ignore
from django.dispatch import receiver # type: ignore
from merchant.models import Seller
from .models import Review,UserProfile,CustomUser


@receiver(post_save, sender=CustomUser)
def create_profile(sender, instance, created, *args, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver([post_save, post_delete], sender=Review)
def update_product_rating(sender, instance, **kwargs):
    """Update product's average rating when reviews change"""
    product = instance.product
    product.save()