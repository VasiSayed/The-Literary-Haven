from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Order, OrderStatusLog


@receiver(post_save, sender=Order)
def order_created_notification(sender, instance, created, **kwargs):
    """
    Send notification when order is created
    """
    if created:
        # TODO: Send email notification to user
        # send_order_confirmation_email(instance)
        
        print(f"New order created: {instance.order_number}")
        print(f"User: {instance.user.email}")
        print(f"Total: ₹{instance.total_amount}")


@receiver(post_save, sender=OrderStatusLog)
def order_status_changed_notification(sender, instance, created, **kwargs):
    """
    Send notification when order status changes
    """
    if created:
        order = instance.order
        status = instance.status
        
        # TODO: Send email notification to user about status change
        # send_status_update_email(order, status)
        
        print(f"Order {order.order_number} status changed to: {status}")
        
        # Special handling for different statuses
        if status == 'shipped':
            # TODO: Send tracking information email
            print(f"Order {order.order_number} has been shipped")
        
        elif status == 'delivered':
            # TODO: Request review/feedback
            print(f"Order {order.order_number} has been delivered")
        
        elif status == 'cancelled':
            # TODO:
            print(f"Order {order.order_number} has been cancelled")


def send_order_confirmation_email(order):
    """
    Send order confirmation email to user
    """
    pass


def send_status_update_email(order, status):
    """
    Send order status update email to user
    """
    pass