from django.shortcuts import render

def home(request):
    return render(request, 'base.html')

def books(request):
    return render(request, 'all-books.html')

def wishlist(request):
    return render(request, 'wishlist.html')

def cart(request):
    return render(request, 'cart.html')

def checkout(request):
    return render(request, 'checkout.html')

def payment(request):
    return render(request, 'payment.html')

def my_orders(request):
    return render(request, 'my-orders.html')

def offers(request):
    return render(request, 'offers.html')
    
def sucess(request):
    return render(request, 'order-success.html')
