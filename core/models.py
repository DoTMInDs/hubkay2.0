from django.db import models
# from django.contrib.auth.models import User
from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator ,MinValueValidator, MaxValueValidator,RegexValidator
from cloudinary.models import CloudinaryField
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError

# Create your models here.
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

class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ('buyer', 'Buyer'),
        ('seller', 'Seller'),
        ('admin', 'Admin'),
    )
    
    # Common fields for all users
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='buyer')
    is_verified = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.username

    @property
    def is_buyer(self):
        return self.user_type == 'buyer'
    
    @property
    def is_seller(self):
        return self.user_type == 'seller'
    
    @property
    def seller_profile(self):
        if hasattr(self, 'seller'):
            return self.seller
        return None

class UserProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField( max_length=15,blank=True,null=True,validators=[RegexValidator(r'^\+?1?\d{9,15}$', "Enter a valid phone number")])
    whatsapp_number = models.CharField(max_length=15, blank=True, null=True)
    profile_picture = CloudinaryField('image', folder='profile_pics', null=True, blank=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    region = models.CharField(max_length=2, choices=RegionChoices.choices, null=True, blank=True)
    location = models.CharField(max_length=100, null=True, blank=True)
    bio = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f"{self.user.username}'s Profile"
    
class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True, help_text="Detailed description of this product category for SEO and user guidance")
    image = CloudinaryField(folder='categories/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)

    def __str__(self):
        return self.name
    
class Product(models.Model):
    seller = models.ForeignKey('merchant.Seller', on_delete=models.CASCADE)
    name = models.CharField(max_length=255,null=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2,validators=[MinValueValidator(0.01)])
    canceled_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    image = CloudinaryField(
        'image',
        folder='products/', 
        blank=True,
        null=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,related_name='products') #Added Category
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)
    
    def save(self, *args, **kwargs):
        if not self.seller.is_verified:
            raise ValidationError("Only verified sellers can list products")
        super().save(*args, **kwargs)
    
    @property
    def average_rating(self):
        """Calculate average rating for the product"""
        reviews = self.reviews.all()
        if reviews.exists():
            return round(reviews.aggregate(models.Avg('rating'))['rating__avg'], 1)
        return 0
    
    @property
    def review_count(self):
        """Get total number of reviews for the product"""
        return self.reviews.count()
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Product"
        verbose_name_plural = "Products"
    
    def __str__(self):
        return self.name
    
class ProductSpecification(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE,related_name='specifications')
    key = models.CharField(max_length=225,null=True,blank=True)
    value = models.TextField(null=True,blank=True)

    def __str__(self):
        return f"{self.key}: {self.value} ({self.product.name})"

class ProductImage(models.Model):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='images')
    attached_image = CloudinaryField(folder='products/',blank=True,null=True)
    
    def __str__(self):
        return f"Image for {self.product.name}"
    
class Order(models.Model):
    STATUS_CHOICES = (
        ('cart', 'Cart'),
        ('ordered', 'Ordered'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled')
    )
    
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders',
        limit_choices_to={'user_type': 'buyer'}
    )
    seller = models.ForeignKey(
        'merchant.Seller',
        on_delete=models.CASCADE,
        related_name='orders'
    )
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    order_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='cart')
    shipping_address = models.CharField(max_length=255, blank=True, null=True)
    payment_method = models.CharField(max_length=50, blank=True, null=True)
    payment_completed = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-order_date']
    
    def update_total_price(self):
        self.total_price = sum(
            op.price_at_purchase * op.quantity 
            for op in self.order_products.all()
        )
        self.save()
        
    def __str__(self):
        return f"Order #{self.id} - {self.buyer.username} ({self.status})"

class OrderProduct(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='order_products')
    product = models.ForeignKey(Product, on_delete=models.CASCADE,related_name='product_orders')
    quantity = models.PositiveIntegerField(default=1)
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        unique_together = ('order', 'product')
    
    @property
    def total_price(self):
        """Calculate total price for this order item"""
        return self.price_at_purchase * self.quantity
    
    def __str__(self):
        return f"{self.quantity} x {self.product.name} in Order #{self.order.id}"
    
class Review(models.Model):
    RATING_CHOICES = [
        (1, '★☆☆☆☆ (Poor)'),
        (2, '★★☆☆☆ (Fair)'),
        (3, '★★★☆☆ (Good)'),
        (4, '★★★★☆ (Very Good)'),
        (5, '★★★★★ (Excellent)'),
    ]
    
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews_given'
    )
    seller = models.ForeignKey(
        'merchant.Seller',
        on_delete=models.CASCADE,
        related_name='reviews_received',
        null=True,
        blank=True
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
        null=True,
        blank=True
    )
    rating = models.PositiveSmallIntegerField(
        choices=RATING_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = [['reviewer', 'product'], ['reviewer', 'seller']]
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'
    
    def __str__(self):
        target = self.product.name if self.product else self.seller.store_name
        return f"Review by {self.reviewer.username} for {target} - {self.rating} stars"

class BlogPost(models.Model):
    """Blog/article model for educational content"""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
    ]
    
    title = models.CharField(max_length=255, help_text="SEO-optimized blog post title")
    slug = models.SlugField(max_length=255, unique=True, help_text="URL-friendly version of title")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blog_posts'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='blog_posts'
    )
    featured_image = CloudinaryField('image', folder='blog/', blank=True, null=True)
    excerpt = models.TextField(max_length=300, help_text="Brief summary for preview")
    content = models.TextField(help_text="Full blog post content")
    meta_description = models.CharField(max_length=160, help_text="SEO meta description")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-published_at', '-created_at']
        verbose_name = 'Blog Post'
        verbose_name_plural = 'Blog Posts'
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if self.status == 'published' and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

class FAQ(models.Model):
    """Frequently Asked Questions for better user guidance"""
    CATEGORY_CHOICES = [
        ('general', 'General'),
        ('buying', 'Buying'),
        ('selling', 'Selling'),
        ('payments', 'Payments'),
        ('shipping', 'Shipping & Delivery'),
        ('returns', 'Returns & Refunds'),
        ('account', 'Account & Security'),
    ]
    
    question = models.CharField(max_length=255)
    answer = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')
    order = models.PositiveIntegerField(default=0, help_text="Display order (lower numbers first)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'
    
    def __str__(self):
        return self.question