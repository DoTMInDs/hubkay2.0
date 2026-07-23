from .models import Order

def cart_context(request):
    """Context processor to provide cart data to all templates"""
    cart = None
    if request.user.is_authenticated:
        try:
            cart = Order.objects.get(buyer=request.user, status='cart')
        except Order.DoesNotExist:
            cart = None
    
    return {
        'cart': cart
    } 