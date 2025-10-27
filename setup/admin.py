from django.contrib import admin
from .models import SidebarLink, Carousel


@admin.register(SidebarLink)
class SidebarLinkAdmin(admin.ModelAdmin):
    """Admin configuration for Sidebar Links"""
    
    list_display = ['title', 'link', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['title', 'link']
    list_editable = ['is_active']
    ordering = [ 'title']
    
    fieldsets = (
        ('Link Information', {
            'fields': ('title', 'link', 'icon')
        }),
        ('Display Settings', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['activate_links', 'deactivate_links']
    
    def activate_links(self, request, queryset):
        """Bulk activate selected links"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} link(s) activated successfully.')
    activate_links.short_description = "Activate selected links"
    
    def deactivate_links(self, request, queryset):
        """Bulk deactivate selected links"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} link(s) deactivated successfully.')
    deactivate_links.short_description = "Deactivate selected links"


@admin.register(Carousel)
class CarouselAdmin(admin.ModelAdmin):
    """Admin configuration for Carousel Slides"""
    
    list_display = ['title', 'button_text', 'order', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['title', 'description', 'button_text']
    list_editable = ['order', 'is_active']
    ordering = ['order', '-created_at']
    
    fieldsets = (
        ('Slide Content', {
            'fields': ('title', 'description', 'button_text', 'link')
        }),
        ('Background Image', {
            'fields': ('background_image', 'background_url'),
            'description': 'Upload an image OR provide an external URL'
        }),
        ('Display Settings', {
            'fields': ('order', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['activate_slides', 'deactivate_slides']
    
    def activate_slides(self, request, queryset):
        """Bulk activate selected slides"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} slide(s) activated successfully.')
    activate_slides.short_description = "Activate selected slides"
    
    def deactivate_slides(self, request, queryset):
        """Bulk deactivate selected slides"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} slide(s) deactivated successfully.')
    deactivate_slides.short_description = "Deactivate selected slides"
    
    class Media:
        css = {
            'all': ('admin/css/custom_admin.css',)
        }
