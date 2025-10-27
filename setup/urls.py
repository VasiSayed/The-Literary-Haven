from django.urls import path
from .views import SidebarLinksAPIView, CarouselAPIView

app_name = 'bookstore'


urlpatterns = [
    path('api/sidebar-links/', SidebarLinksAPIView.as_view(), name='sidebar-links'),
    path('api/carousel/', CarouselAPIView.as_view(), name='carousel'),
]
