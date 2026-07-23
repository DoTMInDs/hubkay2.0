from django.core.management.base import BaseCommand
from core.models import FAQ


class Command(BaseCommand):
    help = 'Populate the database with sample FAQs for AdSense compliance'

    def handle(self, *args, **options):
        self.stdout.write('Populating FAQs...')
        
        faqs = [
            # General Questions
            {
                'category': 'general',
                'question': 'What is HubKay?',
                'answer': 'HubKay is Ghana\'s leading online marketplace that connects verified sellers with buyers across the country. We provide a secure platform for buying and selling quality products with features like buyer protection, secure payments, and reliable delivery services.',
                'order': 1
            },
            {
                'category': 'general',
                'question': 'How does HubKay work?',
                'answer': 'HubKay works as an intermediary platform between sellers and buyers. Sellers list their products on our marketplace after verification, and buyers can browse, compare, and purchase items. We facilitate secure transactions and ensure quality service delivery. All sellers undergo strict verification to maintain marketplace integrity.',
                'order': 2
            },
            {
                'category': 'general',
                'question': 'Is HubKay available throughout Ghana?',
                'answer': 'Yes, HubKay operates nationwide across all 16 regions of Ghana. We have sellers and delivery services covering major cities and towns including Accra, Kumasi, Takoradi, Tamale, Cape Coast, and many more locations.',
                'order': 3
            },
            
            # Buying Questions
            {
                'category': 'buying',
                'question': 'How do I place an order on HubKay?',
                'answer': 'To place an order: 1) Browse products and select items you want, 2) Add them to your cart, 3) Proceed to checkout, 4) Enter your delivery details, 5) Choose your payment method (Pay on Delivery or Online Payment), 6) Confirm your order. You\'ll receive an order confirmation and tracking details via email.',
                'order': 1
            },
            {
                'category': 'buying',
                'question': 'Do I need an account to shop on HubKay?',
                'answer': 'While you can browse products without an account, you need to create a free account to place orders. Having an account allows you to track orders, save favorite items, write reviews, and manage your profile. Registration is quick and only requires basic information.',
                'order': 2
            },
            {
                'category': 'buying',
                'question': 'How can I verify product quality before buying?',
                'answer': 'You can verify product quality by: checking detailed product descriptions and specifications, viewing multiple product images, reading customer reviews and ratings, checking the seller\'s verification badge and ratings, and asking sellers questions through our messaging system. We recommend buying from verified sellers with high ratings.',
                'order': 3
            },
            {
                'category': 'buying',
                'question': 'Can I cancel my order after placing it?',
                'answer': 'Yes, you can cancel orders that haven\'t been shipped yet. Go to your order history, select the order, and click "Cancel Order". Once an order has been shipped, you cannot cancel it but you can initiate a return after delivery if needed. Cancellation policies may vary by seller.',
                'order': 4
            },
            
            # Selling Questions
            {
                'category': 'selling',
                'question': 'How do I become a seller on HubKay?',
                'answer': 'To become a seller: 1) Click "Become a Seller" on our website, 2) Complete the registration form with your business details, 3) Submit required verification documents (business registration, ID, etc.), 4) Wait for verification (usually 2-3 business days), 5) Once approved, set up your store and start listing products. All sellers must undergo verification to maintain marketplace quality.',
                'order': 1
            },
            {
                'category': 'selling',
                'question': 'What are the requirements to sell on HubKay?',
                'answer': 'Requirements include: a valid government-issued ID, business registration documents (for registered businesses), verified phone number and email, business address in Ghana, agreement to our seller terms and conditions, and ability to fulfill orders reliably. Individual sellers without formal business registration can also apply but must meet identity verification requirements.',
                'order': 2
            },
            {
                'category': 'selling',
                'question': 'How much does it cost to sell on HubKay?',
                'answer': 'Seller registration is free. We charge a small commission on each successful sale, which varies by product category (typically 5-15%). There are no monthly fees or hidden charges. You only pay when you make sales. Detailed commission rates are provided during seller registration.',
                'order': 3
            },
            {
                'category': 'selling',
                'question': 'When do I receive payment for my sales?',
                'answer': 'Payments are processed after successful delivery confirmation. For Pay on Delivery orders, payments are typically released within 7 business days after delivery. For online payments, funds are held in escrow and released after the buyer confirms receipt (or automatically after 7 days without dispute). Payments are made to your registered bank account or mobile money account.',
                'order': 4
            },
            
            # Payment Questions
            {
                'category': 'payments',
                'question': 'What payment methods does HubKay accept?',
                'answer': 'We accept multiple payment methods including: Pay on Delivery (cash to delivery agent), Mobile Money (MTN, Vodafone, AirtelTigo), Bank Cards (Visa, Mastercard), and Bank Transfers. Payment availability may vary by seller and location. Pay on Delivery is available for most products.',
                'order': 1
            },
            {
                'category': 'payments',
                'question': 'Is it safe to pay online on HubKay?',
                'answer': 'Yes, all online payments are completely secure. We use industry-standard SSL encryption and secure payment gateways. Your financial information is never stored on our servers. For added security, we offer Pay on Delivery option where you only pay when you receive your order. All transactions are monitored for fraud protection.',
                'order': 2
            },
            {
                'category': 'payments',
                'question': 'What is Pay on Delivery?',
                'answer': 'Pay on Delivery (POD) allows you to pay for your order in cash when it\'s delivered to you. This option provides extra security as you can inspect the product before paying. POD is available for most products and locations. A small POD fee may apply in some cases. You can verify product condition before making payment.',
                'order': 3
            },
            
            # Shipping Questions
            {
                'category': 'shipping',
                'question': 'How long does delivery take?',
                'answer': 'Delivery times vary by location and seller: Major cities (Accra, Kumasi, Takoradi): 2-3 business days. Regional capitals: 3-5 business days. Other areas: 5-7 business days. Express delivery options may be available for faster service. You\'ll receive estimated delivery time at checkout.',
                'order': 1
            },
            {
                'category': 'shipping',
                'question': 'How much does shipping cost?',
                'answer': 'Shipping costs vary by product size, weight, and destination. Standard delivery within major cities typically costs GHS 10-30. We offer free delivery on orders above GHS 150 to most locations. Exact shipping costs are calculated at checkout based on your delivery address. Some sellers offer free shipping promotions.',
                'order': 2
            },
            {
                'category': 'shipping',
                'question': 'Can I track my order?',
                'answer': 'Yes, all orders include tracking. After placing an order, you\'ll receive a tracking number via email and SMS. You can track your order status in real-time through your account dashboard. You\'ll receive notifications when your order is confirmed, shipped, out for delivery, and delivered.',
                'order': 3
            },
            {
                'category': 'shipping',
                'question': 'What if I\'m not available during delivery?',
                'answer': 'If you\'re not available, the delivery agent will contact you to reschedule. We attempt delivery up to 3 times. You can also specify a preferred delivery time or alternative recipient during checkout. For Pay on Delivery orders, the designated person must be able to pay for the order.',
                'order': 4
            },
            
            # Returns Questions
            {
                'category': 'returns',
                'question': 'What is HubKay\'s return policy?',
                'answer': 'We offer a 15-day return policy for most products. Items must be unused, in original packaging with all tags and accessories. To initiate a return: 1) Contact customer support within 15 days of delivery, 2) Provide order number and reason for return, 3) Return items following provided instructions, 4) Receive refund after inspection. Some items like perishables, custom products, or intimate items may not be returnable.',
                'order': 1
            },
            {
                'category': 'returns',
                'question': 'How do I return a product?',
                'answer': 'To return a product: 1) Log into your account and go to Order History, 2) Select the order and click "Request Return", 3) Choose return reason and provide details, 4) Wait for return approval (24-48 hours), 5) Pack the item securely in original packaging, 6) Ship to provided return address or arrange pickup, 7) Receive refund after inspection (5-7 business days).',
                'order': 2
            },
            {
                'category': 'returns',
                'question': 'Who pays for return shipping?',
                'answer': 'Return shipping costs depend on the reason: If product is defective, damaged, or wrong item sent - we cover return shipping. If you changed your mind or ordered wrong size/color - you pay return shipping. For defective/damaged items, we may arrange free pickup. Return shipping costs are communicated during the return request process.',
                'order': 3
            },
            {
                'category': 'returns',
                'question': 'How long does it take to get a refund?',
                'answer': 'Refunds are processed within 5-7 business days after we receive and inspect the returned item. The refund amount depends on payment method: Mobile Money refunds: 1-2 business days, Bank transfers: 3-5 business days, Original card payment: 5-7 business days. You\'ll receive email confirmation when refund is processed.',
                'order': 4
            },
            
            # Account & Security
            {
                'category': 'account',
                'question': 'How do I create a HubKay account?',
                'answer': 'Click "Sign Up" on our homepage, enter your email and create a password, verify your email through the link sent, complete your profile with basic information, and start shopping! Registration is free and takes less than 2 minutes. You can also sign up during checkout.',
                'order': 1
            },
            {
                'category': 'account',
                'question': 'I forgot my password. What should I do?',
                'answer': 'Click "Forgot Password" on the login page, enter your registered email address, check your email for a password reset link (check spam folder if not in inbox), click the link and create a new password, and log in with your new password. The reset link expires in 24 hours.',
                'order': 2
            },
            {
                'category': 'account',
                'question': 'How do I update my account information?',
                'answer': 'Log into your account, go to Profile/Account Settings, click "Edit Profile", update your information (name, phone, address, etc.), and save changes. You can also update your password, email preferences, and delivery addresses. Some information may require verification before updating.',
                'order': 3
            },
            {
                'category': 'account',
                'question': 'Is my personal information secure on HubKay?',
                'answer': 'Absolutely. We take data security very seriously. Your information is encrypted using SSL technology, never shared with third parties without consent, stored on secure servers with regular backups, and protected by multiple security layers. We comply with data protection regulations. Read our Privacy Policy for complete details on how we protect your information.',
                'order': 4
            },
        ]
        
        created_count = 0
        updated_count = 0
        
        for faq_data in faqs:
            faq, created = FAQ.objects.get_or_create(
                question=faq_data['question'],
                defaults={
                    'answer': faq_data['answer'],
                    'category': faq_data['category'],
                    'order': faq_data['order'],
                    'is_active': True
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'Created: {faq.question}'))
            else:
                # Update existing FAQ
                faq.answer = faq_data['answer']
                faq.category = faq_data['category']
                faq.order = faq_data['order']
                faq.is_active = True
                faq.save()
                updated_count += 1
                self.stdout.write(self.style.WARNING(f'Updated: {faq.question}'))
        
        self.stdout.write(self.style.SUCCESS(f'\nSuccessfully populated FAQs!'))
        self.stdout.write(self.style.SUCCESS(f'Created: {created_count}'))
        self.stdout.write(self.style.SUCCESS(f'Updated: {updated_count}'))
        self.stdout.write(self.style.SUCCESS(f'Total: {created_count + updated_count}'))
