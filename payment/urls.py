from django.urls import path
from .views import verify_razorpay_payment

urlpatterns = [
    path('razorpay/verify/', verify_razorpay_payment, name='verify_razorpay_payment'),
]
