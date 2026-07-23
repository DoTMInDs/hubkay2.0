# core/sitemap.py
from django.contrib import sitemaps
from django.urls import reverse
from core.models import Product, Category
from merchant.models import Seller
from django.contrib.auth import get_user_model
from django.conf import settings
from django.contrib.sites.models import Site

User = get_user_model()

class BaseSitemap(sitemaps.Sitemap):
    def get_urls(self, site=None, **kwargs):
        domain = getattr(settings, 'DOMAIN', 'hubkay2-0.vercel.app')
        site = Site(domain=domain, name=domain)
        return super().get_urls(site=site, **kwargs)


class StaticViewSitemap(BaseSitemap):
    priority = 0.8
    changefreq = 'daily'

    def items(self):
        return [
            'home',
            'login',
            'signup',
            'reset_password',
            'profile',
            'cart_view',
            'checkout_view',
            'order_history',
            'all-product',
            'become-seller',
            'vender-center',
        ]

    def location(self, item):
        return reverse(item)


class ProductSitemap(BaseSitemap):
    changefreq = 'weekly'
    priority = 0.9

    def items(self):
        return Product.objects.filter(seller__is_verified=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse('product-detail', kwargs={'product_id': obj.pk})


class CategorySitemap(BaseSitemap):
    changefreq = 'monthly'
    priority = 0.7

    def items(self):
        return Category.objects.filter(products__isnull=False).distinct().order_by('id')

    def location(self, obj):
        return reverse('all-product', kwargs={'category_id': obj.pk})


class SellerSitemap(BaseSitemap):
    changefreq = 'weekly'
    priority = 0.6

    def items(self):
        return Seller.objects.filter(is_verified=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        # Returns the seller's products page
        return reverse('seller-products', kwargs={'seller_id': obj.pk})