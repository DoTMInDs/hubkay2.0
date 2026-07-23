from django.urls import path
from . import views

urlpatterns = [
    path('vender_center/', views.vender_center, name='vender-center'),
    path('become_seller/', views.become_seller, name='become-seller'),
    path('seller_profile/', views.seller_profile, name='seller-profile'),
    path('seller/add_product/', views.add_product, name='add-product'),
    path('seller/orders/', views.seller_orders, name='seller-orders'),
    path('seller/order/<int:order_id>/', views.order_detail, name='seller-order-detail'),
    path('seller/order/<int:order_id>/update-status/', views.update_order_status, name='update-order-status'),
    path('seller_review/', views.seller_review, name='seller_review'),
    path('seller/manage_product/', views.manage_product, name='manage-product'),
    path('seller/edit_product/<int:product_id>/', views.edit_product, name='edit-product'),
]
