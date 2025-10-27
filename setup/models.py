from django.db import models
from django.core.validators import URLValidator

class SidebarLink(models.Model):
    """Model for managing sidebar navigation links"""
    title = models.CharField(
        max_length=100,
        help_text="Display text for the sidebar link"
    )
    link = models.CharField(
        max_length=255,
        validators=[URLValidator()],
        help_text="URL or path for the link (e.g., /all-books or https://example.com)"
    )
    icon = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Font Awesome icon class (e.g., fas fa-home)"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this link is visible in the sidebar"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = [ 'title']
        verbose_name = "Sidebar Link"
        verbose_name_plural = "Sidebar Links"
    
    def __str__(self):
        return f"{self.title} ({'Active' if self.is_active else 'Inactive'})"


class Carousel(models.Model):
    """Model for managing homepage carousel slides"""
    
    title = models.CharField(
        max_length=200,
        help_text="Main heading text for the carousel slide"
    )
    description = models.TextField(
        help_text="Subtitle or description text"
    )
    button_text = models.CharField(
        max_length=50,
        default="Learn More",
        help_text="Text to display on the button"
    )
    link = models.CharField(
        max_length=255,
        validators=[URLValidator()],
        help_text="URL where the button should redirect"
    )
    background_image = models.ImageField(
        upload_to='carousel_images/',
        blank=True,
        null=True,
        help_text="Background image for the carousel slide"
    )
    background_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text="External URL for background image (if not uploading)"
    )
    order = models.IntegerField(
        default=0,
        help_text="Display order of slides (lower numbers appear first)"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this slide is visible in the carousel"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = "Carousel Slide"
        verbose_name_plural = "Carousel Slides"
    
    def __str__(self):
        return f"{self.title} (Order: {self.order}, {'Active' if self.is_active else 'Inactive'})"
    
    def get_background_image(self):
        """Returns the appropriate background image URL"""
        if self.background_image:
            return self.background_image.url
        return self.background_url or ''
    