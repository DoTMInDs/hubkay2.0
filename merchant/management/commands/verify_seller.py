from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from merchant.models import Seller
from core.utils import send_seller_verification_email

User = get_user_model()

class Command(BaseCommand):
    help = 'Verify or reject seller applications'

    def add_arguments(self, parser):
        parser.add_argument('seller_id', type=int, help='ID of the seller to verify')
        parser.add_argument('--approve', action='store_true', help='Approve the seller application')
        parser.add_argument('--reject', action='store_true', help='Reject the seller application')
        parser.add_argument('--reason', type=str, help='Reason for rejection (optional)')

    def handle(self, *args, **options):
        seller_id = options['seller_id']
        approve = options['approve']
        reject = options['reject']
        reason = options.get('reason', '')

        if not approve and not reject:
            raise CommandError('Please specify either --approve or --reject')

        if approve and reject:
            raise CommandError('Cannot specify both --approve and --reject')

        try:
            seller = Seller.objects.get(id=seller_id)
        except Seller.DoesNotExist:
            raise CommandError(f'Seller with ID {seller_id} does not exist')

        if approve:
            if seller.is_verified:
                self.stdout.write(
                    self.style.WARNING(f'Seller {seller.store_name} is already verified')
                )
                return

            seller.is_verified = True
            seller.save()

            # Send approval email
            try:
                send_seller_verification_email(seller.user, seller, is_approved=True)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully approved seller {seller.store_name} and sent notification email'
                    )
                )
            except Exception as e:
                self.stdout.write(
                    self.style.WARNING(
                        f'Approved seller {seller.store_name} but failed to send email: {e}'
                    )
                )

        elif reject:
            if not seller.is_verified:
                self.stdout.write(
                    self.style.WARNING(f'Seller {seller.store_name} is already unverified')
                )
                return

            seller.is_verified = False
            seller.save()

            # Send rejection email
            try:
                send_seller_verification_email(seller.user, seller, is_approved=False)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully rejected seller {seller.store_name} and sent notification email'
                    )
                )
            except Exception as e:
                self.stdout.write(
                    self.style.WARNING(
                        f'Rejected seller {seller.store_name} but failed to send email: {e}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seller {seller.store_name} (ID: {seller_id}) status updated successfully'
            )
        ) 