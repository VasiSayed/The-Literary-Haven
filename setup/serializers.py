from rest_framework import serializers
from .models import SidebarLink, Carousel


class SidebarLinkSerializer(serializers.ModelSerializer):
    """Serializer for active Sidebar Links"""
    
    class Meta:
        model = SidebarLink
        fields = ['id', 'title', 'link', 'icon']


class CarouselSerializer(serializers.ModelSerializer):
    """Serializer for active Carousel slides (max 5)"""
    
    background_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Carousel
        fields = [
            'id',
            'title',
            'description',
            'button_text',
            'link',
            'background_image_url',
            'order'
        ]
    
    def get_background_image_url(self, obj):
        """Get the appropriate background image URL"""
        return obj.get_background_image()
    