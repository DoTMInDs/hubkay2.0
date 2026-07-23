from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count, Sum, Min, Max, Avg
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone

from .forms import CreateUserForm, UserUpdateForm, ReviewForm
from .models import Category, Product, Order, OrderProduct, ProductSpecification, Review, UserProfile, BlogPost, FAQ
from merchant.models import Seller,RegionChoices
from .utils import send_welcome_email, send_seller_verification_email

from django.contrib.sitemaps import Sitemap
from django.db.models import Count
from django.views.generic import TemplateView
from merchant.models import Seller

User = get_user_model()

# Authentication views (login, logout, signup) remain the same
def login_user(request):
    if request.method == 'POST':
        username = request.POST.get("username")
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            next_url = request.POST.get('next')
            messages.success(request, "Logged In successfully!!")
            
            # Redirect staff users to staff dashboard
            if user.is_staff:
                return redirect('staff-dashboard')
            
            if next_url:
                return redirect(next_url)
            else:
                return redirect('home')
        messages.error(request, "Please input a valid username and password")
       
    return render(request, 'core/accounts/user/login.html')

def logout_user(request):
    logout(request)
    messages.success(request, "Logged Out successfully!!")
    return redirect('home')
    
def sign_up(request):
    if request.method == "POST":
        form = CreateUserForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.user_type = 'buyer'  # Set default user type to 'buyer'
            user.save()
            
            # Send welcome email
            try:
                send_welcome_email(user)
            except Exception as e:
                # Log the error but don't prevent registration
                print(f"Error sending welcome email: {e}")
            
            messages.success(request, "You have successfully registered an account!!")
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('home')
            else:
                messages.error(request, "Failed to authenticate after registration")
                return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = CreateUserForm()
       
    context = {'form': form}
    return render(request, 'core/accounts/user/signup.html', context)

# Staff Dashboard Views
@staff_member_required
def staff_dashboard(request):
    """Main staff dashboard"""
    # Get seller statistics
    total_sellers = Seller.objects.count()
    pending_sellers = Seller.objects.filter(is_verified=False).count()
    verified_sellers = Seller.objects.filter(is_verified=True).count()
    active_sellers = Seller.objects.filter(is_verified=True, user__is_active=True).count()
    
    # Get order statistics
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='ordered').count()
    completed_orders = Order.objects.filter(status='delivered').count()
    cancelled_orders = Order.objects.filter(status='cancelled').count()
    
    # Get recent sellers
    recent_sellers = Seller.objects.select_related('user').order_by('-created_at')[:5]
    
    context = {
        'total_sellers': total_sellers,
        'pending_sellers': pending_sellers,
        'verified_sellers': verified_sellers,
        'active_sellers': active_sellers,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'completed_orders': completed_orders,
        'cancelled_orders': cancelled_orders,
        'recent_sellers': recent_sellers,
    }
    return render(request, 'core/staff/dashboard.html', context)

@staff_member_required
def staff_sellers_list(request):
    """List all sellers with filtering and pagination"""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    region_filter = request.GET.get('region', '')
    search_query = request.GET.get('search', '')
    
    # Start with all sellers
    sellers = Seller.objects.select_related('user').order_by('-created_at')
    
    # Apply filters
    if status_filter == 'pending':
        sellers = sellers.filter(is_verified=False)
    elif status_filter == 'verified':
        sellers = sellers.filter(is_verified=True)
    elif status_filter == 'active':
        sellers = sellers.filter(is_verified=True, user__is_active=True)
    elif status_filter == 'inactive':
        sellers = sellers.filter(user__is_active=False)
    
    if region_filter:
        sellers = sellers.filter(region=region_filter)
    
    if search_query:
        sellers = sellers.filter(
            Q(store_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(business_phone__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(sellers, 20)  # Show 20 sellers per page
    page_number = request.GET.get('page')
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    context = {
        'sellers': page_obj,
        'status_filter': status_filter,
        'region_filter': region_filter,
        'search_query': search_query,
        'region_choices': RegionChoices.choices,
        'total_count': paginator.count,
    }
    return render(request, 'core/staff/sellers_list.html', context)

@staff_member_required
def staff_seller_detail(request, seller_id):
    """Detailed view of a specific seller"""
    seller = get_object_or_404(Seller.objects.select_related('user'), id=seller_id)
    
    # Get seller's products
    products = Product.objects.filter(seller=seller).order_by('-created_at')
    
    # Get seller's orders
    orders = Order.objects.filter(seller=seller).order_by('-order_date')
    
    context = {
        'seller': seller,
        'products': products,
        'orders': orders,
    }
    return render(request, 'core/staff/seller_detail.html', context)

@staff_member_required
def staff_manage_products(request):
    """Staff view to manage all products across all sellers"""
    # Get filter parameters
    seller_filter = request.GET.get('seller', '')
    category_filter = request.GET.get('category', '')
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    # Start with all products
    products = Product.objects.select_related('seller__user', 'category').order_by('-created_at')
    
    # Apply filters
    if seller_filter:
        products = products.filter(seller_id=seller_filter)
    
    if category_filter:
        products = products.filter(category_id=category_filter)
    
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(seller__store_name__icontains=search_query)
        )
    
    if status_filter == 'verified_seller':
        products = products.filter(seller__is_verified=True)
    elif status_filter == 'unverified_seller':
        products = products.filter(seller__is_verified=False)
    
    # Pagination
    paginator = Paginator(products, 20)  # Show 20 products per page
    page_number = request.GET.get('page')
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    # Get all sellers and categories for filters
    sellers = Seller.objects.select_related('user').order_by('store_name')
    categories = Category.objects.all().order_by('name')
    
    context = {
        'products': page_obj,
        'sellers': sellers,
        'categories': categories,
        'seller_filter': seller_filter,
        'category_filter': category_filter,
        'search_query': search_query,
        'status_filter': status_filter,
        'total_count': paginator.count,
    }
    return render(request, 'core/staff/manage_products.html', context)

@staff_member_required
def staff_manage_orders(request):
    """Staff view to manage all orders across all sellers"""
    # Get filter parameters
    seller_filter = request.GET.get('seller', '')
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Start with all orders
    orders = Order.objects.select_related('buyer', 'seller__user').prefetch_related('order_products__product').order_by('-order_date')
    
    # Apply filters
    if seller_filter:
        orders = orders.filter(seller_id=seller_filter)
    
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    if search_query:
        orders = orders.filter(
            Q(id__icontains=search_query) |
            Q(buyer__username__icontains=search_query) |
            Q(buyer__email__icontains=search_query) |
            Q(seller__store_name__icontains=search_query)
        )
    
    if date_from:
        orders = orders.filter(order_date__date__gte=date_from)
    
    if date_to:
        orders = orders.filter(order_date__date__lte=date_to)
    
    # Pagination
    paginator = Paginator(orders, 20)  # Show 20 orders per page
    page_number = request.GET.get('page')
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    # Get all sellers for filters
    sellers = Seller.objects.select_related('user').order_by('store_name')
    
    # Get order statistics
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    completed_orders = Order.objects.filter(status='completed').count()
    cancelled_orders = Order.objects.filter(status='cancelled').count()
    
    context = {
        'orders': page_obj,
        'sellers': sellers,
        'seller_filter': seller_filter,
        'status_filter': status_filter,
        'search_query': search_query,
        'date_from': date_from,
        'date_to': date_to,
        'total_count': paginator.count,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'completed_orders': completed_orders,
        'cancelled_orders': cancelled_orders,
    }
    return render(request, 'core/staff/manage_orders.html', context)

@staff_member_required
@require_POST
def staff_verify_seller(request, seller_id):
    """Verify a seller account"""
    seller = get_object_or_404(Seller, id=seller_id)
    
    if seller.is_verified:
        messages.warning(request, f"Seller {seller.store_name} is already verified.")
        return redirect('staff-seller-detail', seller_id=seller_id)
    
    seller.is_verified = True
    seller.save()
    
    # Send verification email
    try:
        send_seller_verification_email(seller.user, seller, is_approved=True)
        messages.success(request, f"Seller {seller.store_name} has been verified and notification email sent.")
    except Exception as e:
        messages.warning(request, f"Seller {seller.store_name} verified but failed to send email: {e}")
    
    return redirect('staff-seller-detail', seller_id=seller_id)

@staff_member_required
@require_POST
def staff_reject_seller(request, seller_id):
    """Reject a seller account"""
    seller = get_object_or_404(Seller, id=seller_id)
    
    if not seller.is_verified:
        messages.warning(request, f"Seller {seller.store_name} is already unverified.")
        return redirect('staff-seller-detail', seller_id=seller_id)
    
    seller.is_verified = False
    seller.was_rejected = True
    seller.save()
    
    # Send rejection email
    try:
        send_seller_verification_email(seller.user, seller, is_approved=False)
        messages.success(request, f"Seller {seller.store_name} has been rejected and notification email sent.")
    except Exception as e:
        messages.warning(request, f"Seller {seller.store_name} rejected but failed to send email: {e}")
    
    return redirect('staff-seller-detail', seller_id=seller_id)

@staff_member_required
@require_POST
def staff_toggle_seller_status(request, seller_id):
    """Enable or disable a seller account"""
    seller = get_object_or_404(Seller, id=seller_id)
    
    if seller.user.is_active:
        seller.user.is_active = False
        action = "disabled"
    else:
        seller.user.is_active = True
        action = "enabled"
    
    seller.user.save()
    
    messages.success(request, f"Seller {seller.store_name} has been {action}.")
    return redirect('staff-seller-detail', seller_id=seller_id)

@staff_member_required
@require_POST
def staff_bulk_verify_sellers(request):
    """Bulk verify multiple sellers"""
    seller_ids = request.POST.getlist('seller_ids')
    
    if not seller_ids:
        messages.error(request, "No sellers selected.")
        return redirect('staff-sellers-list')
    
    verified_count = 0
    email_sent_count = 0
    
    for seller_id in seller_ids:
        try:
            seller = Seller.objects.get(id=seller_id)
            if not seller.is_verified:
                seller.is_verified = True
                seller.save()
                verified_count += 1
                
                # Send verification email
                try:
                    send_seller_verification_email(seller.user, seller, is_approved=True)
                    email_sent_count += 1
                except Exception as e:
                    print(f"Failed to send email to {seller.user.email}: {e}")
        except Seller.DoesNotExist:
            continue
    
    messages.success(request, f"Successfully verified {verified_count} seller(s). {email_sent_count} notification email(s) sent.")
    return redirect('staff-sellers-list')

@staff_member_required
@require_POST
def staff_bulk_reject_sellers(request):
    """Bulk reject multiple sellers"""
    seller_ids = request.POST.getlist('seller_ids')
    
    if not seller_ids:
        messages.error(request, "No sellers selected.")
        return redirect('staff-sellers-list')
    
    rejected_count = 0
    email_sent_count = 0
    
    for seller_id in seller_ids:
        try:
            seller = Seller.objects.get(id=seller_id)
            if seller.is_verified:
                seller.is_verified = False
                seller.was_rejected = True
                seller.save()
                rejected_count += 1
                
                # Send rejection email
                try:
                    send_seller_verification_email(seller.user, seller, is_approved=False)
                    email_sent_count += 1
                except Exception as e:
                    print(f"Failed to send email to {seller.user.email}: {e}")
        except Seller.DoesNotExist:
            continue
    
    messages.success(request, f"Successfully rejected {rejected_count} seller(s). {email_sent_count} notification email(s) sent.")
    return redirect('staff-sellers-list')

@login_required
def profile_view(request):
    user = request.user
    buyer_profile = get_object_or_404(UserProfile, user=user)
    region_choices = RegionChoices.choices
    if request.method == "POST":
        form = UserUpdateForm(request.POST, request.FILES, instance=buyer_profile)
        if form.is_valid():
            # Save the profile form
            buyer_profile = form.save()
            
            # Update user fields
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.save()
            
            messages.success(request, "Profile updated successfully!")
            return redirect('profile')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = UserUpdateForm(instance=buyer_profile)
    
    context = {
        'buyer_profile': buyer_profile,
        'user': user,
        'form': form,
        'region_choices': region_choices
    }
    return render(request, 'core/accounts/profile/profile.html', context)

def home(request, category_id=None):
    products = Product.objects.all()
    cart = None
    search_query = request.GET.get('search', '')
    
    if request.user.is_authenticated:
        try:
            cart = Order.objects.get(buyer=request.user, status='cart')
        except Order.DoesNotExist:
            pass

    # Apply search filter if query exists
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    
    # Apply category filter if present
    if category_id:
        products = products.filter(category__id=category_id)
    
    # Get different product sets for homepage
    if not search_query and not category_id:
        # Featured products (products with high ratings or from featured categories)
        featured_products = products.filter(
            category__is_featured=True
        ).order_by('-created_at')[:8]
        
        # New arrivals (recently added products)
        new_arrivals = products.order_by('-created_at')[:8]
        
        # Popular products (products with most orders)
        popular_products = products.annotate(
            order_count=Count('product_orders')
        ).filter(order_count__gt=0).order_by('-order_count')[:8]
        
        # Trending products (products with recent orders)
        trending_products = products.filter(
            product_orders__order__order_date__gte=timezone.now() - timezone.timedelta(days=30)
        ).distinct().order_by('-created_at')[:8]
        
        # Categories with product counts
        categories_with_counts = Category.objects.annotate(
            product_count=Count('products')
        ).filter(product_count__gt=0).order_by('-product_count')[:6]
        
        # Featured categories
        featured_categories = Category.objects.filter(is_featured=True)[:3]
        
        # Get some random products for variety
        random_products = products.order_by('?')[:12]
        
        context = {
            'cart': cart,
            'featured_products': featured_products,
            'new_arrivals': new_arrivals,
            'popular_products': popular_products,
            'trending_products': trending_products,
            'random_products': random_products,
            'categories': categories_with_counts,
            'featured_categories': featured_categories,
            'homepage': True,
            'search_query': search_query,
        }
    else:
        # For search or category filtered results
        context = {
            'cart': cart,
            'products': products,
            'categories': Category.objects.all()[:3],
            'homepage': False,
            'search_query': search_query,
        }
    
    return render(request, 'core/home.html', context)

def all_product(request, category_id=None):
    filter_query = request.GET.get('search', '')
    sort_by = request.GET.get('sort', 'newest')  # Default sort by newest
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    
    product_list = Product.objects.all()
    
    # Apply category filter if present
    if category_id:
        category = get_object_or_404(Category, id=category_id)
        product_list = product_list.filter(category_id=category_id)
    
    # Apply search filter if query exists
    if filter_query:
        product_list = product_list.filter(
            Q(name__icontains=filter_query) |
            Q(description__icontains=filter_query) |
            Q(category__name__icontains=filter_query) 
        ).distinct()

    # Apply price filters
    if min_price:
        product_list = product_list.filter(price__gte=float(min_price))
    if max_price:
        product_list = product_list.filter(price__lte=float(max_price))

    # Apply sorting
    if sort_by == 'newest':
        product_list = product_list.order_by('-created_at')
    elif sort_by == 'oldest':
        product_list = product_list.order_by('created_at')
    elif sort_by == 'price_low':
        product_list = product_list.order_by('price')
    elif sort_by == 'price_high':
        product_list = product_list.order_by('-price')
    elif sort_by == 'popular':
        product_list = product_list.annotate(
            order_count=Count('product_orders')
        ).order_by('-order_count')
    elif sort_by == 'rating':
        product_list = product_list.annotate(
            avg_rating=Avg('reviews__rating')
        ).order_by('-avg_rating')

    # Handle cart separately from pagination
    cart = None
    if request.user.is_authenticated:
        try:
            cart = Order.objects.get(buyer=request.user, status='cart')
        except Order.DoesNotExist:
            pass
            # messages.info(request, "You don't have an active cart.")

    # Pagination logic
    paginator = Paginator(product_list, 20)  # Show 20 products per page
    page = request.GET.get('page')
    
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)
    
    # Get categories with product counts for sidebar
    categories_with_counts = Category.objects.annotate(
        product_count=Count('products')
    ).filter(product_count__gt=0).order_by('-product_count')
    
    # Get price range for filter
    price_range = product_list.aggregate(
        min_price=Min('price'),
        max_price=Max('price')
    )
    
    # Get featured categories
    featured_categories = Category.objects.filter(is_featured=True)[:6]
    
    context = {
        'cart': cart,
        'products': products,
        'categories': categories_with_counts,
        'featured_categories': featured_categories,
        'current_category': category if category_id else None,
        'current_category_id': category_id,
        'search_query': filter_query,
        'sort_by': sort_by,
        'min_price': min_price,
        'max_price': max_price,
        'price_range': price_range,
        'total_products': paginator.count,
    }
    return render(request, 'core/products/all-product.html', context)

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    specs = ProductSpecification.objects.filter(product=product)
    reviews = Review.objects.filter(product=product).order_by('-created_at')
    cart = None
    
    if request.user.is_authenticated:
        try:
            cart = Order.objects.get(buyer=request.user, status='cart')
        except Order.DoesNotExist:
            pass
    
    # Get related products from the same seller
    related_products = Product.objects.filter(
        seller=product.seller
    ).exclude(id=product.id).order_by('-created_at')[:6]
    
    # Get products from the same category
    category_products = Product.objects.filter(
        category=product.category
    ).exclude(id=product.id).order_by('-created_at')[:6]
    
    # Get seller statistics
    seller_products_count = Product.objects.filter(seller=product.seller).count()
    seller_reviews_count = Review.objects.filter(seller=product.seller).count()
    seller_avg_rating = Review.objects.filter(seller=product.seller).aggregate(
        avg_rating=Avg('rating')
    )['avg_rating'] or 0
    
    # Get review statistics
    review_stats = {
        'total': reviews.count(),
        'average': product.average_rating,
        'five_star': reviews.filter(rating=5).count(),
        'four_star': reviews.filter(rating=4).count(),
        'three_star': reviews.filter(rating=3).count(),
        'two_star': reviews.filter(rating=2).count(),
        'one_star': reviews.filter(rating=1).count(),
    }
    
    # Calculate discount percentage if there's a canceled price
    discount_percentage = 0
    if product.canceled_price and product.canceled_price > product.price:
        discount_percentage = round(((product.canceled_price - product.price) / product.canceled_price) * 100)
    
    context = {
        'product': product,
        'cart': cart,
        'specs': specs,
        'reviews': reviews,
        'related_products': related_products,
        'category_products': category_products,
        'seller_products_count': seller_products_count,
        'seller_reviews_count': seller_reviews_count,
        'seller_avg_rating': round(seller_avg_rating, 1),
        'review_stats': review_stats,
        'discount_percentage': discount_percentage,
    }
    return render(request, 'core/products/product_detail.html', context)

@login_required
def cart_view(request):
    try:
        cart = Order.objects.get(buyer=request.user, status='cart')
    except Order.DoesNotExist:
        cart = None
        
    context = {
        'cart': cart
    }
    return render(request, 'core/products/cart.html', context)

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    
    # Check if user already has a cart with a different seller
    try:
        existing_cart = Order.objects.get(buyer=request.user, status='cart')
        # if existing_cart.seller != product.seller:
        #     messages.error(request, f"You can only order from one seller at a time. Please complete your current order or remove items from your cart.")
        #     return redirect('cart_view')
        cart = existing_cart
    except Order.DoesNotExist:
        # Create new cart with the product's seller
        cart = Order.objects.create(buyer=request.user, seller=product.seller, status='cart')
    
    order_product, created = OrderProduct.objects.get_or_create(
        order=cart,
        product=product,
        defaults={'price_at_purchase': product.price, 'quantity': quantity}
    )
    if not created:
        order_product.quantity += quantity
        order_product.save()
    messages.success(request, f"{product.name} has been added to your cart.")
    
    cart.update_total_price()
    return redirect('all-product')

@login_required
def checkout_view(request):
    try:
        cart = Order.objects.get(buyer=request.user, status='cart')
        seller_profile = cart.seller
    except Order.DoesNotExist:
        cart = None
        seller_profile = None
    
    # Get user profile
    try:
        profile = request.user.profile
    except:
        profile = None
    
    context = {
        'user': request.user,
        'cart': cart,
        'seller_profile': seller_profile,
        'profile': profile
    }
    return render(request, "core/products/checkout.html", context)
@login_required
def confirm_checkout_view(request):
    if request.method == 'POST':
        cart = get_object_or_404(Order, buyer=request.user, status='cart')
        payment_method = request.POST.get('payment_method', 'mobile_money')
        
        # Update order with payment method
        cart.payment_method = payment_method
        
        if payment_method in ['mobile_money', 'cash']:
            # For cash on delivery or mobile money, mark as ordered immediately
            cart.status = 'ordered'
            cart.save()
            messages.success(request, "Your order has been completed successfully!")
            return redirect('order_confirmation')
        else:
            # For other payment methods, redirect to payment
            cart.save()
            return redirect('payments:initialize_payment', order_id=cart.id)
    
    # If not POST, redirect to checkout
    return redirect('checkout_view')

@login_required
def update_quantity(request, item_id, action):
    order_product = get_object_or_404(OrderProduct, id=item_id, order__buyer=request.user)
    
    if action == 'increment':
        order_product.quantity += 1
    elif action == 'decrement' and order_product.quantity > 1:
        order_product.quantity -= 1
        
    order_product.save()
    order_product.order.update_total_price()
    return redirect('cart_view')

@login_required
def remove_from_cart(request, item_id):
    try:
        order_product = get_object_or_404(OrderProduct, id=item_id, order__buyer=request.user)
        order = order_product.order  # Store the order reference before deleting
        product_name = order_product.product.name
        order_product.delete()
        order.update_total_price()
        messages.success(request, f"{product_name} removed from cart successfully.")
    except OrderProduct.DoesNotExist:
        messages.error(request, "Item not found in your cart.")
    except Exception as e:
        messages.error(request, "An error occurred while removing the item from cart.")
        print(f"Error removing item from cart: {e}")
    
    return redirect('cart_view')

@login_required
def order_confirmation(request):
    # Get the most recent completed order
    order = Order.objects.filter(
        buyer=request.user,
        status='ordered'
    ).order_by('-order_date').first()
    return render(request, 'core/orders/order_confirmation.html', {'order': order})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related('buyer')
            .prefetch_related('order_products__product'),
        id=order_id,
        buyer=request.user
    )
    return render(request, 'core/orders/order_details.html', {
        'order': order
    })       

@staff_member_required
def staff_order_detail(request, order_id):
    """Staff view to see order details for any order"""
    order = get_object_or_404(
        Order.objects.select_related('buyer', 'seller__user')
            .prefetch_related('order_products__product'),
        id=order_id
    )
    return render(request, 'core/staff/order_detail.html', {
        'order': order
    })

@login_required
def order_history(request):
    orders = Order.objects.filter(
        buyer=request.user,
        # status='ordered',
        # is_archived=False,
    ).exclude(status='cart').select_related('buyer').order_by('-order_date')
    
    return render(request, 'core/orders/order_history.html', {
        'orders': orders
    }) 


@login_required
def reviews_view(request):
    reviews = Review.objects.filter(reviewer=request.user).order_by('-created_at')
    context = {
        "reviews": reviews
    }
    return render(request, 'core/review/reviews.html', context)

@login_required
def submit_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    existing_review = Review.objects.filter(reviewer=request.user, product=product).first()
    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=existing_review)
        if form.is_valid():
            review = form.save(commit=False)
            review.reviewer = request.user
            review.product = product
            review.save()
            messages.success(request, 'Thank you for your review!')
            return redirect('product-detail', product_id=product.id)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = ReviewForm(instance=existing_review)
    return render(request, 'core/review/submit_review.html', {'form': form})

@login_required
def edit_review(request, review_id):
    review = get_object_or_404(Review, id=review_id, reviewer=request.user)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your review has been updated successfully.')
            return redirect('reviews')
    else:
        form = ReviewForm(instance=review)
    
    return render(request, 'core/review/edit_review.html', {'form': form, 'review': review})

@login_required
def delete_review(request, review_id):
    review = get_object_or_404(Review, id=review_id, reviewer=request.user)
    if request.method == 'POST':
        product_id = review.product.id
        review.delete()
        messages.success(request, 'Your review has been deleted.')
        return redirect('product-detail', product_id=product_id)
    return redirect('reviews')

def seller_products(request, seller_id):
    seller = get_object_or_404(Seller, id=seller_id)
    products = Product.objects.filter(seller=seller).order_by('-created_at')
    context = {
        'seller': seller,
        'products': products,
    }
    return render(request, 'core/products/seller_products.html', context)

def custom_404(request, exception):
    return render(request, '404.html', status=404)

def custom_500(request):
    return render(request, '500.html', status=500)

def custom_403(request, exception):
    return render(request, '403.html', status=403)

def custom_400(request, exception):
    return render(request, '400.html', status=400)


# Sitemap classes
def sitemap_index(request):
    return render(request, 'core/sitemap.html')



# class HTMLSitemapView(TemplateView):
#     template_name = 'core/html_sitemap.html'
    
    # def get_context_data(self, **kwargs):
    #     context = super().get_context_data(**kwargs)
        
    #     # Get all active products
    #     context['products'] = Product.objects.filter(
    #         is_active=True, 
    #         is_approved=True
    #     ).select_related('category', 'seller').order_by('-created_at')[:100]
        
    #     # Get all categories
    #     context['categories'] = Category.objects.annotate(
    #         product_count=Count('products')
    #     ).filter(product_count__gt=0)
        
    #     # Get all approved sellers
    #     context['sellers'] = Seller.objects.filter(
    #         is_approved=True, 
    #         is_active=True
    #     ).select_related('user')
        
    #     # Get total counts
    #     context['total_products'] = Product.objects.filter(
    #         is_active=True, 
    #         is_approved=True
    #     ).count()
    #     context['total_categories'] = Category.objects.count()
    #     context['total_sellers'] = Seller.objects.filter(
    #         is_approved=True, 
    #         is_active=True
    #     ).count()
        
    #     return context
    
class PrivacyPolicyView(TemplateView):
    template_name = 'core/privacy_policy.html'

class TermsOfServiceView(TemplateView):
    template_name = 'core/terms_of_service.html'

class AboutUsView(TemplateView):
    template_name = 'core/about.html'

class ContactUsView(TemplateView):
    template_name = 'core/contact.html'

class DisclaimerView(TemplateView):
    template_name = 'core/disclaimer.html'

class GuidesView(TemplateView):
    template_name = 'core/guides.html'

class FAQView(TemplateView):
    template_name = 'core/faq.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['faqs'] = FAQ.objects.filter(is_active=True).order_by('order', 'category')
        context['faq_categories'] = FAQ.CATEGORY_CHOICES
        return context

def blog_list(request):
    """Display list of published blog posts"""
    blog_posts = BlogPost.objects.filter(status='published').select_related('author', 'category')
    
    # Pagination
    paginator = Paginator(blog_posts, 9)  # 9 posts per page
    page = request.GET.get('page')
    try:
        posts = paginator.page(page)
    except PageNotAnInteger:
        posts = paginator.page(1)
    except EmptyPage:
        posts = paginator.page(paginator.num_pages)
    
    context = {
        'posts': posts,
        'page_obj': posts,
    }
    return render(request, 'core/blog_list.html', context)

def blog_detail(request, slug):
    """Display individual blog post"""
    post = get_object_or_404(BlogPost, slug=slug, status='published')
    
    # Increment views count
    post.views_count += 1
    post.save(update_fields=['views_count'])
    
    # Get related posts
    related_posts = BlogPost.objects.filter(
        status='published',
        category=post.category
    ).exclude(id=post.id).order_by('-published_at')[:3]
    
    context = {
        'post': post,
        'related_posts': related_posts,
    }
    return render(request, 'core/blog_detail.html', context)