from django import forms 
from django.contrib.auth import get_user_model
from .models import CustomUser,UserProfile, Product, Category, ProductSpecification, ProductImage, Review
from django.contrib.auth.forms import UserCreationForm 
from django.forms import inlineformset_factory
from merchant.models import Seller
from cloudinary.forms import CloudinaryFileField

User = get_user_model()

class CreateUserForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ["username", "first_name", "last_name", 
                  "email", "password1", "password2",
                ]
    
    def __init__(self, *args, **kwargs):
        super(CreateUserForm, self).__init__(*args, **kwargs)
        for fieldname in self.fields:
            self.fields[fieldname].help_text = None

class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ["phone_number", "whatsapp_number", 
                  "profile_picture", "address",
                 "region", "location", "bio",
                ]
    
    def __init__(self, *args, **kwargs):
        super(UserUpdateForm, self).__init__(*args, **kwargs)
        for fieldname in self.fields:
            self.fields[fieldname].help_text = None

class ProductForm(forms.ModelForm):
    name = forms.CharField(label="", widget=forms.TextInput(attrs={'placeholder': 'Enter product name....'}))
    
    class Meta:
        model = Product
        fields = ["category", "name", "description", "price", "canceled_price", "image"]
        widgets = {
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 5}),
        }

class CategoryForm(forms.ModelForm):
    name = forms.CharField(label="", widget=forms.TextInput(attrs={'placeholder': 'Enter category name....'}))
    
    class Meta:
        model = Category
        fields = ["name", "image", "is_featured"]
        widgets = {
            'image': forms.FileInput(attrs={'accept': 'image/*'})
        }

SpecificationFormSet = inlineformset_factory(
    Product,
    ProductSpecification,
    fields=('key', 'value'),
    extra=3,
    can_delete=True,
    widgets={
        'key': forms.TextInput(attrs={'placeholder': 'Enter specification name...'}),
        'value': forms.Textarea(attrs={'placeholder': 'Enter specification value...', 'rows': 4}),
    }
)

class ProductImageForm(forms.ModelForm):
    attached_image = CloudinaryFileField(
        options={'folder': 'product_images'}
    )
    
    class Meta:
        model = ProductImage
        fields = ["attached_image"]
        widgets = {
            'attached_image': forms.FileInput(attrs={
                'class': 'form-control-file',
                'accept': 'image/*'
            })
        }

ProductImageFormSet = inlineformset_factory(
    Product,
    ProductImage,
    form=ProductImageForm,
    fields=('attached_image',),
    extra=3,
    can_delete=True,
    max_num=6,
    validate_max=True,
)

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 4}),
        }