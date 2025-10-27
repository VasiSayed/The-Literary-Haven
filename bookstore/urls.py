from django.contrib import admin
from django.urls import path, include
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from . import views
from django.conf import settings
from django.conf.urls.static import static

schema_view = get_schema_view(
    openapi.Info(
        title="Online Bookstore API",
        default_version='v1',
        description="API documentation for Online Bookstore project",
        terms_of_service="https://www.adengage.digital/",
        contact=openapi.Contact(email="vasihsayed@gmail.com"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('home/', views.home, name='home'),
    path('books/', views.books, name='books'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('cart/', views.cart, name='cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('payment/', views.payment, name='payment'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('offers/', views.offers, name='offers'),
    path('success/', views.sucess, name='success'),
    path('api/auth/', include('accounts.urls')),
    path('api/setup/', include('setup.urls')),
    path('api/books/', include('books.urls')),
    path('api/cart/', include('cart.urls')),
    path('api/orders/', include('order.urls')),
    path('api/payments/', include('payment.urls')),

    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]   + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)