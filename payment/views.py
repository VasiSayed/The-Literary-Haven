from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from razorpay.errors import SignatureVerificationError
from order.views import client
from .models import Payment
from rest_framework.views import Response
from django.utils import timezone

@api_view(['POST'])
@csrf_exempt
def verify_razorpay_payment(request):
    data = request.data
    razorpay_order_id = data.get('razorpay_order_id')
    razorpay_payment_id = data.get('razorpay_payment_id')
    razorpay_signature = data.get('razorpay_signature')
    
    payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
    
    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        })
        payment.razorpay_payment_id = razorpay_payment_id
        payment.razorpay_signature = razorpay_signature
        payment.payment_status = 'completed'
        payment.payment_date = timezone.now()
        payment.save()
        
        payment.order.status = 'confirmed'
        payment.order.save()
        
        return Response({"success": True})
    
    except SignatureVerificationError:
        payment.payment_status = 'failed'
        payment.save()
        return Response({"error": "Payment verification failed"}, status=400)
