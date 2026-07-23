from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings


def send_welcome_email(user):
    """
    Send welcome email to newly registered users
    """
    domain = getattr(settings, 'DOMAIN', None)
    if not domain:
        domain = 'hubkay2-0.vercel.app'
    subject = 'Welcome to HubKay - Your Account Has Been Created!'
    
    # HTML version of the email
    html_message = render_to_string('core/emails/welcome_email.html', {
        'user': user,
        'domain': domain,
        'site_name': getattr(settings, 'SITE_NAME', 'HubKay')
    })
    
    # Plain text version
    plain_message = strip_tags(html_message)
    
    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'essetech@zohomail.com'),
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending welcome email: {e}")
        return False


def send_seller_request_email(user, seller):
    """
    Send confirmation email to users who request to become sellers
    """
    subject = 'Seller Application Received - HubKay'
    
    # HTML version of the email
    html_message = render_to_string('core/emails/seller_request_email.html', {
        'user': user,
        'seller': seller,
        'site_name': getattr(settings, 'SITE_NAME', 'HubKay')
    })
    
    # Plain text version
    plain_message = strip_tags(html_message)
    
    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'essetech@zohomail.com'),
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending seller request email: {e}")
        return False


def send_seller_verification_email(user, seller, is_approved=True):
    """
    Send email notification when seller account is verified or rejected
    """
    if is_approved:
        subject = 'Congratulations! Your Seller Account Has Been Verified - HubKay'
        template = 'core/emails/seller_approved_email.html'
    else:
        subject = 'Seller Account Verification Update - HubKay'
        template = 'core/emails/seller_rejected_email.html'
    
    # HTML version of the email
    html_message = render_to_string(template, {
        'user': user,
        'seller': seller,
        'site_name': getattr(settings, 'SITE_NAME', 'HubKay')
    })
    
    # Plain text version
    plain_message = strip_tags(html_message)
    
    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'essetech@zohomail.com'),
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error sending seller verification email: {e}")
        return False 