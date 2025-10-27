from rest_framework import serializers
from django.utils import timezone
from decimal import Decimal
from .models import Order, OrderItem, OrderStatusLog, Coupon
from decimal import Decimal
from django.db import transaction
from books.models import Book
from order.models import Order, OrderItem, OrderStatusLog, Payment, Coupon
from payment.serializer import PaymentSerializer

class OrderItemSerializer(serializers.ModelSerializer):
    book_id = serializers.IntegerField(write_only=True)  
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_author = serializers.CharField(source='book.author', read_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'book_id', 'book', 'book_title', 'book_author', 'quantity', 'price', 'subtotal']
        read_only_fields = ['book', 'price', 'subtotal']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError("Quantity must be at least 1")
        return value



class OrderStatusLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStatusLog
        fields = ['id', 'status', 'timestamp']
        read_only_fields = ['timestamp']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_logs = OrderStatusLogSerializer(many=True, read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)

    payment = PaymentSerializer(read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'user', 'user_email', 'order_number', 'status', 'total_amount',
            'shipping_address', 'shipping_city', 'shipping_state',
            'shipping_pincode', 'shipping_phone', 'notes',
            'items', 'status_logs', 'payment',   
            'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'order_number', 'total_amount', 'created_at', 'updated_at']



class OrderCreateSerializer(serializers.ModelSerializer):
    coupon_code = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    items = OrderItemSerializer(many=True, write_only=True)

    class Meta:
        model = Order
        fields = [
            'shipping_address', 'shipping_city', 'shipping_state',
            'shipping_pincode', 'shipping_phone', 'notes', 'items', 'coupon_code'
        ]

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Order must have at least one item")
        return value

    def validate_coupon_code(self, value):
        if value:
            try:
                coupon = Coupon.objects.get(code=value.upper())
                if not coupon.active:
                    raise serializers.ValidationError("This coupon is not active")
                now = timezone.now()
                if now < coupon.valid_from or now > coupon.valid_to:
                    raise serializers.ValidationError("This coupon is not valid at this time")
                self.context['coupon'] = coupon
            except Coupon.DoesNotExist:
                raise serializers.ValidationError("Invalid coupon code")
        return value

    def validate(self, attrs):
        items = attrs.get('items', [])
        total = Decimal('0.00')

        # Check stock and calculate total
        for item_data in items:
            book_id = item_data['book_id']
            quantity = item_data['quantity']
            book = Book.objects.get(id=book_id)
            if book.stock_quantity < quantity:
                raise serializers.ValidationError(f"Insufficient stock for {book.title}")
            total += book.price * quantity

        self.context['original_total'] = total
        coupon = self.context.get('coupon')
        discount_amount = Decimal('0.00')

        if coupon:
            user = self.context['request'].user

            if coupon.for_first_user and Order.objects.filter(user=user).exists():
                raise serializers.ValidationError({'coupon_code': "This coupon is only for first-time users"})

            if coupon.min_amount and total < coupon.min_amount:
                raise serializers.ValidationError({'coupon_code': f"Minimum order amount ₹{coupon.min_amount} required"})

            discount_amount = (total * coupon.discount_percent) / 100
            if coupon.upto_amount and discount_amount > coupon.upto_amount:
                discount_amount = Decimal(coupon.upto_amount)

        final_total = total - discount_amount
        self.context['discount_amount'] = discount_amount
        self.context['final_total'] = final_total
        self.context['applied_coupon'] = coupon
        return attrs

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        validated_data.pop('coupon_code', None)
        user = self.context['request'].user
        final_total = self.context['final_total']
        discount_amount = self.context.get('discount_amount', Decimal('0.00'))
        applied_coupon = self.context.get('applied_coupon')

        import uuid
        order_number = f"ORD-{uuid.uuid4().hex[:10].upper()}"

        with transaction.atomic():
            # Create Order
            order = Order.objects.create(
                user=user,
                order_number=order_number,
                total_amount=final_total,
                **validated_data
            )

            # Create Order Items and reduce stock safely
            for item_data in items_data:
                book_id = item_data['book_id']
                quantity = item_data['quantity']
                book = Book.objects.select_for_update().get(id=book_id)
                
                if book.stock_quantity < quantity:
                    raise serializers.ValidationError(f"Insufficient stock for {book.title}")

                OrderItem.objects.create(
                    order=order,
                    book=book,
                    quantity=quantity,
                    price=book.price
                )

                book.stock_quantity -= quantity
                book.save()

            # Log initial status
            OrderStatusLog.objects.create(order=order, status='pending')

            # Optionally attach coupon info
            if applied_coupon:
                order.coupon = applied_coupon
                order.save()

        return order


class OrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.STATUS_CHOICES)
    
    def validate_status(self, value):
        order = self.context.get('order')
        if order and order.status == 'cancelled':
            raise serializers.ValidationError("Cannot update status of cancelled order")
        if order and order.status == 'delivered':
            raise serializers.ValidationError("Cannot update status of delivered order")
        return value
    
    def update(self, instance, validated_data):
        new_status = validated_data['status']
        instance.status = new_status
        instance.save()
        
        OrderStatusLog.objects.create(
            order=instance,
            status=new_status
        )
        
        return instance


class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = [
            'id', 'code', 'discount_percent', 'for_first_user',
            'upto_amount', 'min_amount', 'valid_from', 'valid_to', 'active'
        ]
        read_only_fields = ['id']
    
    def validate_code(self, value):
        return value.upper()
    
    def validate(self, attrs):
        valid_from = attrs.get('valid_from')
        valid_to = attrs.get('valid_to')
        
        if valid_from and valid_to and valid_from >= valid_to:
            raise serializers.ValidationError("valid_to must be after valid_from")
        
        discount_percent = attrs.get('discount_percent')
        if discount_percent and (discount_percent < 0 or discount_percent > 100):
            raise serializers.ValidationError("Discount percent must be between 0 and 100")
        
        return attrs


class CouponValidateSerializer(serializers.Serializer):
    """Serializer to validate coupon without creating an order"""
    code = serializers.CharField()
    order_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    
    def validate(self, attrs):
        code = attrs.get('code')
        order_amount = attrs.get('order_amount')
        user = self.context['request'].user
        
        try:
            coupon = Coupon.objects.get(code=code.upper())
        except Coupon.DoesNotExist:
            raise serializers.ValidationError({"code": "Invalid coupon code"})
        
        # Check if coupon is active
        if not coupon.active:
            raise serializers.ValidationError({"code": "This coupon is not active"})
        
        now = timezone.now()
        if now < coupon.valid_from:
            raise serializers.ValidationError({"code": "This coupon is not yet valid"})
        if now > coupon.valid_to:
            raise serializers.ValidationError({"code": "This coupon has expired"})
        
        if coupon.for_first_user:
            existing_orders = Order.objects.filter(user=user).exists()
            if existing_orders:
                raise serializers.ValidationError({
                    "code": "This coupon is only for first-time users"
                })
        
        if coupon.min_amount and order_amount < coupon.min_amount:
            raise serializers.ValidationError({
                "code": f"Minimum order amount of ₹{coupon.min_amount} required"
            })
        
        discount_amount = (order_amount * coupon.discount_percent) / 100
        
        if coupon.upto_amount and discount_amount > coupon.upto_amount:
            discount_amount = Decimal(coupon.upto_amount)
        
        final_amount = order_amount - discount_amount
        
        attrs['coupon'] = coupon
        attrs['discount_amount'] = discount_amount
        attrs['final_amount'] = final_amount
        
        return attrs
    
    