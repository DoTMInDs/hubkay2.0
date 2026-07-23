from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.contrib.sitemaps.views import sitemap
from django.views.generic import TemplateView
from .views import PrivacyPolicyView, TermsOfServiceView, AboutUsView, ContactUsView, DisclaimerView, GuidesView, FAQView
from .sitemap import (
    StaticViewSitemap, 
    ProductSitemap, 
    CategorySitemap, 
    SellerSitemap
)

# Create sitemaps dictionary
sitemaps = {
    'static': StaticViewSitemap,
    'products': ProductSitemap,
    'categories': CategorySitemap,
    'sellers': SellerSitemap,
}

urlpatterns = [
    path('', views.home, name='home'),
    path('login_user/', views.login_user, name='login'),
    path('sign_up/', views.sign_up, name='signup'),
    path('logout_user/', views.logout_user, name='logout'),
    path('profile/', views.profile_view, name='profile'),

    path('reset_password/', auth_views.PasswordResetView.as_view(template_name='core/accounts/password/password_reset.html',
                                                                 email_template_name='core/accounts/password/password_reset_email.html'),
                                                                   name='reset_password'),
    path('reset_password_sent/', auth_views.PasswordResetDoneView.as_view(template_name='core/accounts/password/password_reset_done.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/',auth_views.PasswordResetConfirmView.as_view(template_name='core/accounts/password/password_reset_confirm.html'), name='password_reset_confirm'),
    path('reset_password_complete/', auth_views.PasswordResetCompleteView.as_view(template_name='core/accounts/password/password_reset_complete.html'), name='password_reset_complete'),
    
    
    path('product/all/', views.all_product, name='all-product'),
    path('product/all/<int:category_id>/', views.all_product, name='all-product'),
    path('product/<int:product_id>/', views.product_detail, name='product-detail'),
    
    path('add_to_cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.cart_view, name='cart_view'),
    path('cart/checkout/confirm/', views.checkout_view, name='checkout_view'),
    path('cart/checkout/', views.confirm_checkout_view, name='confirm_checkout'),
    path('order/confirmation/', views.order_confirmation, name='order_confirmation'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/history/', views.order_history, name='order_history'),
    
    path('update_quantity/<int:item_id>/<str:action>/', views.update_quantity, name='update_quantity'),
    path('remove_from_cart/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    
    path('reviews/', views.reviews_view, name='reviews'),
    path('product/<int:product_id>/review/', views.submit_review, name='submit_review'),
    path('reviews/edit/<int:review_id>/', views.edit_review, name='edit_review'),
    path('reviews/delete/<int:review_id>/', views.delete_review, name='delete_review'),
    
    # Staff Dashboard URLs
    path('staff/', views.staff_dashboard, name='staff-dashboard'),
    path('staff/sellers/', views.staff_sellers_list, name='staff-sellers-list'),
    path('staff/seller/<int:seller_id>/', views.staff_seller_detail, name='staff-seller-detail'),
    path('staff/seller/<int:seller_id>/verify/', views.staff_verify_seller, name='staff-verify-seller'),
    path('staff/seller/<int:seller_id>/reject/', views.staff_reject_seller, name='staff-reject-seller'),
    path('staff/seller/<int:seller_id>/toggle-status/', views.staff_toggle_seller_status, name='staff-toggle-seller-status'),
    path('staff/sellers/bulk-verify/', views.staff_bulk_verify_sellers, name='staff-bulk-verify-sellers'),
    path('staff/sellers/bulk-reject/', views.staff_bulk_reject_sellers, name='staff-bulk-reject-sellers'),
    path('staff/products/', views.staff_manage_products, name='staff-manage-products'),
    path('staff/orders/', views.staff_manage_orders, name='staff-manage-orders'),
    path('staff/orders/<int:order_id>/', views.staff_order_detail, name='staff-order-detail'),
    path('seller/<int:seller_id>/products/', views.seller_products, name='seller-products'),

    # Sitemap URLs
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain'), name='robots'),
    path('sitemap/', views.sitemap_index, name='html_sitemap'),
    path('privacy-policy/', PrivacyPolicyView.as_view(), name='privacy_policy'),
    path('terms-of-service/', TermsOfServiceView.as_view(), name='terms_of_service'),
    path('about-us/', AboutUsView.as_view(), name='about_us'),
    path('contact-us/', ContactUsView.as_view(), name='contact_us'),
    path('disclaimer/', DisclaimerView.as_view(), name='disclaimer'),
    path('guides/', GuidesView.as_view(), name='guides'),
    path('faq/', FAQView.as_view(), name='faq'),
    path('blog/', views.blog_list, name='blog_list'),
    path('blog/<slug:slug>/', views.blog_detail, name='blog_detail'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    # path('sitemap/', views.HTMLSitemapView.as_view(), name='html_sitemap'),
]