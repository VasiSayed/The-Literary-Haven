from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser,AllowAny
from django.shortcuts import get_object_or_404
from .models import Order, OrderItem, Coupon
from .serializers import (
    OrderSerializer, OrderCreateSerializer, OrderStatusUpdateSerializer,
    CouponSerializer, CouponValidateSerializer
)
from decimal import Decimal
from .models import Coupon
from payment.models import Payment
from django.utils import timezone
import razorpay
from django.conf import settings

client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

def create_razorpay_order(amount, currency="INR", receipt=None):
    """
    amount: in paise
    """
    order_data = {
        "amount": int(amount * 100),  
        "currency": currency,
        "receipt": receipt,
        "payment_capture": 1  
    }
    razorpay_order = client.order.create(order_data)
    return razorpay_order


class OrderViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Order CRUD operations
    """
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Order.objects.all().prefetch_related('items', 'status_logs')
        return Order.objects.filter(user=user).prefetch_related('items', 'status_logs')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        elif self.action == 'update_status':
            return OrderStatusUpdateSerializer
        return OrderSerializer
    

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        
        original_total = order.total_amount
        discount_amount = Decimal(0)
        applied_coupon = None
        
        coupon_code = request.data.get('coupon_code')
        if coupon_code:
            try:
                coupon = Coupon.objects.get(code=coupon_code)
                valid, message = coupon.is_valid_for_user(request.user, order.total_amount)
                if not valid:
                    return Response({"error": message}, status=400)
                
                discount_amount = coupon.get_discount_amount(order.total_amount)
                order.total_amount -= discount_amount
                order.save()
                applied_coupon = coupon
            except Coupon.DoesNotExist:
                return Response({"error": "Invalid coupon code"}, status=400)
        
        payment_method = request.data.get('payment_method', 'cod')
        
        if payment_method == 'cod':
            Payment.objects.create(
                order=order,
                payment_method='cod',
                payment_status='pending',
                amount=order.total_amount
            )
            response_data = OrderSerializer(order).data

        elif payment_method == 'razorpay':
            razorpay_order = create_razorpay_order(float(Decimal(order.total_amount)), receipt=order.order_number)
            Payment.objects.create(
                order=order,
                payment_method='razorpay',
                payment_status='pending',
                amount=order.total_amount,
                razorpay_order_id=razorpay_order['id']
            )
            response_data = {
                "order": OrderSerializer(order).data,
                "razorpay_order": razorpay_order
            }
            print(response_data)
        else:
            return Response({"error": "Invalid payment method"}, status=400)
        
        if applied_coupon:
            response_data['discount_info'] = {
                'coupon_code': applied_coupon.code,
                'original_amount': str(original_total),
                'discount_amount': str(discount_amount),
                'final_amount': str(order.total_amount)
            }
        print('final response',response_data)
        return Response(response_data, status=201)




    def list(self, request, *args, **kwargs):
        """List all orders for the user"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        """Get details of a specific order"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    @action(detail=True, methods=['patch'], permission_classes=[IsAdminUser])
    def update_status(self, request, pk=None):
        """Update order status (Admin only)"""
        order = self.get_object()
        serializer = OrderStatusUpdateSerializer(
            order, 
            data=request.data, 
            context={'order': order}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        response_serializer = OrderSerializer(order)
        return Response(response_serializer.data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an order (User can cancel their own pending orders)"""
        order = self.get_object()
        
        if order.status in ['delivered', 'cancelled']:
            return Response(
                {'error': f'Cannot cancel {order.status} order'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = OrderStatusUpdateSerializer(
            order,
            data={'status': 'cancelled'},
            context={'order': order}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        response_serializer = OrderSerializer(order)
        return Response(response_serializer.data)
    
    @action(detail=False, methods=['get'])
    def my_orders(self, request):
        """Get current user's orders"""
        orders = Order.objects.filter(user=request.user).prefetch_related('items', 'status_logs')
        serializer = self.get_serializer(orders, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def order_stats(self, request):
        """Get order statistics for the user"""
        user = request.user
        orders = Order.objects.filter(user=user)
        
        stats = {
            'total_orders': orders.count(),
            'pending_orders': orders.filter(status='pending').count(),
            'confirmed_orders': orders.filter(status='confirmed').count(),
            'processing_orders': orders.filter(status='processing').count(),
            'shipped_orders': orders.filter(status='shipped').count(),
            'delivered_orders': orders.filter(status='delivered').count(),
            'cancelled_orders': orders.filter(status='cancelled').count(),
            'total_spent': sum(order.total_amount for order in orders if order.status != 'cancelled')
        }
        
        return Response(stats)
    

class CouponViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Coupon CRUD operations (Admin only for create/update/delete)
    """
    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsAdminUser]
        elif self.action in ['validate']:
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = [AllowAny]
        return [permission() for permission in permission_classes]
    
    def list(self, request, *args, **kwargs):
        """List active coupons"""
        if not request.user.is_staff:
            queryset = self.queryset.filter(active=True)
        else:
            queryset = self.queryset
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    
    @action(detail=False, methods=['post'])
    def validate(self, request):
        """Validate a coupon code with order amount"""
        serializer = CouponValidateSerializer(
            data=request.data,
            context={'request': request}
        )
        
        if serializer.is_valid():
            data = serializer.validated_data
            return Response({
                'valid': True,
                'message': 'Coupon is valid',
                'coupon_code': data['coupon'].code,
                'discount_percent': data['coupon'].discount_percent,
                'order_amount': str(data['order_amount']),
                'discount_amount': str(data['discount_amount']),
                'final_amount': str(data['final_amount'])
            })
        else:
            return Response({
                'valid': False,
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        