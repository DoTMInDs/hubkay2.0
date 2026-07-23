# core/sitemap.py
from django.contrib import sitemaps
from django.urls import reverse
from core.models import Product, Category
from merchant.models import Seller
from django.contrib.auth import get_user_model

User = get_user_model()

class StaticViewSitemap(sitemaps.Sitemap):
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


class ProductSitemap(sitemaps.Sitemap):
    changefreq = 'weekly'
    priority = 0.9

    def items(self):
        return Product.objects.filter(seller__is_verified=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse('product-detail', kwargs={'product_id': obj.pk})


class CategorySitemap(sitemaps.Sitemap):
    changefreq = 'monthly'
    priority = 0.7

    def items(self):
        return Category.objects.filter(products__isnull=False).distinct().order_by('id')

    def location(self, obj):
        return reverse('all-product', kwargs={'category_id': obj.pk})


class SellerSitemap(sitemaps.Sitemap):
    changefreq = 'weekly'
    priority = 0.6

    def items(self):
        return Seller.objects.filter(is_verified=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        # Returns the seller's products page
        return reverse('seller-products', kwargs={'seller_id': obj.pk})