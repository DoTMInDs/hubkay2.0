from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required 
from django.contrib.auth.decorators import user_passes_test
from django.db import transaction
from django.forms import formset_factory
from django.contrib.auth import get_user_model
from django.contrib.admin.views.decorators import staff_member_required
from .models import Seller

from django.db import transaction
import logging
from core.models import (
    Product, 
    Category, 
    ProductSpecification, 
    ProductImage,
    Review,
    Order,
    OrderProduct
)
# Set up logging
logger = logging.getLogger(__name__)

from core.forms import ProductForm, CategoryForm, SpecificationFormSet, ProductImageFormSet
from merchant.models import Seller
from .forms import SellerProfileForm
from merchant.models import RegionChoices
from core.utils import send_seller_request_email

from django.utils import timezone
from django.db.models import Sum

User = get_user_model()

def is_verified_seller(user):
    return user.is_authenticated and user.is_seller and hasattr(user, 'seller') and user.seller.is_verified

@login_required
@user_passes_test(is_verified_seller, login_url='home')
def vender_center(request):
    if not hasattr(request.user, 'seller'):
        messages.error(request, "You need to create a seller profile first")
        return redirect('become-seller')
    
    seller = request.user.seller
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Category added successfully!")
            return redirect('vender-center')      
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = CategoryForm() 
    
    # Get recent activities
    recent_activities = []
    
    # Recent orders (last 7 days)
    recent_orders = Order.objects.filter(
        seller=seller,
        order_date__gte=timezone.now() - timezone.timedelta(days=7)
    ).exclude(status='cart').order_by('-order_date')[:5]
    
    for order in recent_orders:
        recent_activities.append({
            'type': 'order',
            'title': f'New order #{order.id} received',
            'description': f'Order from {order.buyer.username} - GHS {order.total_price}',
            'timestamp': order.order_date,
            'status': order.status,
            'icon': 'shopping-cart',
            'color': 'blue'
        })
    
    # Recent products (last 7 days)
    recent_products = Product.objects.filter(
        seller=seller,
        created_at__gte=timezone.now() - timezone.timedelta(days=7)
    ).order_by('-created_at')[:3]
    
    for product in recent_products:
        recent_activities.append({
            'type': 'product',
            'title': f'New product added: {product.name}',
            'description': f'Price: GHS {product.price}',
            'timestamp': product.created_at,
            'icon': 'package',
            'color': 'green'
        })
    
    # Recent reviews (last 7 days)
    recent_reviews = Review.objects.filter(
        product__seller=seller,
        created_at__gte=timezone.now() - timezone.timedelta(days=7)
    ).order_by('-created_at')[:3]
    
    for review in recent_reviews:
        recent_activities.append({
            'type': 'review',
            'title': f'New review for {review.product.name}',
            'description': f'{review.rating}★ - {review.comment[:50]}...' if len(review.comment) > 50 else f'{review.rating}★ - {review.comment}',
            'timestamp': review.created_at,
            'icon': 'star',
            'color': 'yellow'
        })
    
    # Low stock alerts (products with quantity < 5)
    low_stock_products = Product.objects.filter(
        seller=seller
    ).annotate(
        total_ordered=Sum('product_orders__quantity')
    ).filter(
        total_ordered__gte=5  # Assuming products start with 10 units
    )[:3]
    
    for product in low_stock_products:
        recent_activities.append({
            'type': 'stock',
            'title': f'Low stock alert: {product.name}',
            'description': 'Consider restocking this product',
            'timestamp': timezone.now(),
            'icon': 'alert-triangle',
            'color': 'red'
        })
    
    # Sort activities by timestamp (most recent first)
    recent_activities.sort(key=lambda x: x['timestamp'], reverse=True)
    
    # Get statistics
    total_products = Product.objects.filter(seller=seller).count()
    total_orders = Order.objects.filter(seller=seller).exclude(status='cart').count()
    pending_orders = Order.objects.filter(seller=seller, status='ordered').count()
    total_revenue = Order.objects.filter(
        seller=seller, 
        status='delivered'
    ).aggregate(total=Sum('total_price'))['total'] or 0
    
    context = {
        'seller': seller,
        'is_verified': seller.is_verified,
        'products_count': total_products,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'total_revenue': total_revenue,
        'recent_activities': recent_activities[:10],  # Limit to 10 most recent
        "form": form
    }
    return render(request, 'vender/vender_center.html', context)

@login_required
def become_seller(request):
    # Prevent duplicate seller profiles
    if hasattr(request.user, 'seller'):
        return redirect('vender-center')
    
    # Prevent non-buyers from becoming sellers
    if not request.user.is_buyer:
        messages.error(request, "Only buyers can become sellers")
        return redirect('home')
    
    region_choices = RegionChoices.choices

    if request.method == 'POST':
        form = SellerProfileForm(request.POST, request.FILES)
        if form.is_valid():
            # First, update the user's type to seller
            request.user.user_type = 'seller'
            request.user.save()
            
            # Then create the seller profile
            seller = form.save(commit=False)
            seller.user = request.user
            seller.is_verified = False  # New sellers are unverified by default
            seller.save()
            
            # Send seller request confirmation email
            try:
                send_seller_request_email(request.user, seller)
                messages.success(request, "Seller request email sent successfully!")
            except Exception as e:
                # Log the error but don't prevent seller creation
                print(f"Error sending seller request email: {e}")
                messages.warning(request, "Seller request email could not be sent. Please check your email settings.")
            
            messages.success(request, "Your seller application is under review. You will be notified once verified.")
            return redirect('home')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = SellerProfileForm()
    context = {
        'form': form,
        'region_choices': region_choices
    }
    return render(request, 'seller/become_seller.html', context)

@login_required
def seller_profile(request):
    user = request.user
    if not hasattr(user, 'seller'):
        return redirect('become-seller')
    
    seller_profile = get_object_or_404(Seller, user=user)
    
    if request.method == "POST":
        form = SellerProfileForm(request.POST, request.FILES, instance=seller_profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'You have successfully updated your profile!')
            return redirect('seller-profile')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = SellerProfileForm(instance=seller_profile)
    
    context = {
        "form": form,
        "seller_profile": seller_profile,
        "user": user,
    }
    return render(request, 'seller/seller_profile.html', context)

@login_required
def add_product(request):
    if not hasattr(request.user, 'seller'):
        return redirect('become-seller')
    
    if not request.user.seller.is_verified:
        messages.error(request, "Your seller account needs to be verified before you can add products")
        return redirect('home')

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        
        # Handle specifications
        specs = []
        # Get all POST data keys that start with 'spec_name['
        spec_keys = [key for key in request.POST.keys() if key.startswith('spec_name[')]
        
        for key in spec_keys:
            # Extract the index from the key (e.g., 'spec_name[1]' -> '1')
            index = key.replace('spec_name[', '').replace(']', '')
            spec_name = request.POST.get(f'spec_name[{index}]')
            spec_value = request.POST.get(f'spec_value[{index}]')
            
            if spec_name and spec_value:
                specs.append({'key': spec_name, 'value': spec_value})

        # Handle images
        main_image = request.FILES.get('main_image')
        additional_images = request.FILES.getlist('additional_images')
        
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Save main product
                    product = form.save(commit=False)
                    product.seller = request.user.seller
                    
                    # Handle main image
                    if main_image:
                        product.image = main_image
                    
                    product.save()

                    # Save specifications
                    for spec in specs:
                        ProductSpecification.objects.create(
                            product=product,
                            key=spec['key'],
                            value=spec['value']
                        )

                    # Save additional images
                    for image in additional_images:
                        ProductImage.objects.create(
                            product=product,
                            attached_image=image
                        )

                    messages.success(request, 'Product added successfully!')
                    return redirect('manage-product')

            except Exception as e:
                messages.error(request, f"Error saving product: {str(e)}")
                logger.error(f"Error saving product: {str(e)}")
        else:
            messages.error(request, "Please fix the errors below")
            logger.error(f"Form errors: {form.errors}")

    else:
        form = ProductForm(initial={
            'seller': request.user.seller
        })

    context = {
        "form": form,
        'categories': Category.objects.all(),
    }
    return render(request, 'vender/add-product.html', context)


@login_required
def seller_review(request):
    reviews = Review.objects.filter(product__seller=request.user.seller)
    context = {
        'reviews': reviews
    }
    return render(request, 'vender/seller_review.html', context)

@login_required
@user_passes_test(is_verified_seller, login_url='home')
def manage_product(request):
    seller = request.user.seller
    products = Product.objects.filter(seller=seller).select_related('category')
    categories = Category.objects.all()    
    context = {
        "products": products,
        "categories": categories,
    }
    return render(request, 'vender/manage-product.html', context)

@login_required
def edit_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        formset = SpecificationFormSet(request.POST, instance=product)
        image_formset = ProductImageFormSet(request.POST, request.FILES, instance=product)
        
        if form.is_valid() and formset.is_valid() and image_formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()
                image_formset.save()     
            messages.success(request, 'Product updated successfully!')
            return redirect('manage-product') 
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = ProductForm(instance=product)
        formset = SpecificationFormSet(instance=product)
        image_formset = ProductImageFormSet(instance=product)
    context = {
        'form': form,
        'formset': formset,
        'image_formset': image_formset,
        'product': product,
        'is_editing': True  
    }
    return render(request, 'vender/edit-product.html', context)

@login_required
@user_passes_test(is_verified_seller, login_url='home')
def seller_orders(request):
    """Display all orders for the seller"""
    if not hasattr(request.user, 'seller'):
        return redirect('become-seller')
    
    seller = request.user.seller
    
    # Get status filter from query parameters
    status_filter = request.GET.get('status', '')
    
    # Get orders for this seller, excluding cart items
    orders = Order.objects.filter(
        seller=seller
    ).exclude(status='cart').select_related(
        'buyer'
    ).prefetch_related(
        'order_products__product'
    ).order_by('-order_date')
    
    # Apply status filter if provided
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Get order statistics
    total_orders = Order.objects.filter(seller=seller).exclude(status='cart').count()
    pending_orders = Order.objects.filter(seller=seller, status='ordered').count()
    shipped_orders = Order.objects.filter(seller=seller, status='shipped').count()
    delivered_orders = Order.objects.filter(seller=seller, status='delivered').count()
    
    context = {
        'orders': orders,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'shipped_orders': shipped_orders,
        'delivered_orders': delivered_orders,
        'current_status': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    }
    return render(request, 'vender/seller_orders.html', context)

@login_required
@user_passes_test(is_verified_seller, login_url='home')
def order_detail(request, order_id):
    """Display detailed view of a specific order"""
    if not hasattr(request.user, 'seller'):
        return redirect('become-seller')
    
    seller = request.user.seller
    
    # Get the order, ensuring it belongs to this seller
    order = get_object_or_404(
        Order.objects.select_related('buyer').prefetch_related('order_products__product'),
        id=order_id,
        seller=seller
    )
    
    context = {
        'order': order,
        'status_choices': Order.STATUS_CHOICES,
    }
    return render(request, 'vender/order_detail.html', context)

@login_required
@user_passes_test(is_verified_seller, login_url='home')
def update_order_status(request, order_id):
    """Update the status of an order"""
    if not hasattr(request.user, 'seller'):
        messages.error(request, 'Unauthorized access')
        return redirect('seller-orders')
    
    if request.method != 'POST':
        messages.error(request, 'Invalid request method')
        return redirect('seller-orders')
    
    seller = request.user.seller
    
    # Get the order, ensuring it belongs to this seller
    order = get_object_or_404(Order, id=order_id, seller=seller)
    
    new_status = request.POST.get('status')
    
    if new_status not in dict(Order.STATUS_CHOICES):
        messages.error(request, 'Invalid status provided')
        return redirect('seller-order-detail', order_id=order_id)
    
    # Update the order status
    old_status = order.status
    order.status = new_status
    order.save()
    
    # Prepare status display name
    status_display = dict(Order.STATUS_CHOICES)[new_status]
    
    messages.success(request, f'Order #{order.id} status updated from {old_status} to {new_status}')
    
    # Redirect back to the order detail page
    return redirect('seller-order-detail', order_id=order_id)