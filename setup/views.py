from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import SidebarLink, Carousel
from .serializers import SidebarLinkSerializer, CarouselSerializer


class SidebarLinksAPIView(APIView):
    """
    API endpoint to get all active sidebar links
    GET /api/sidebar-links/
    """
    
    def get(self, request):
        """Return all active sidebar links ordered by title"""
        sidebar_links = SidebarLink.objects.filter(is_active=True).order_by('title')
        serializer = SidebarLinkSerializer(sidebar_links, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CarouselAPIView(APIView):
    """
    API endpoint to get active carousel slides (maximum 5)
    GET /api/carousel/
    """
    
    def get(self, request):
        """Return maximum 5 active carousel slides ordered by order field"""
        carousel_slides = Carousel.objects.filter(
            is_active=True
        ).order_by('order')[:5]  
        
        serializer = CarouselSerializer(carousel_slides, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    