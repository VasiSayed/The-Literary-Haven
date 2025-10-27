from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta
import random

ROLECHOICE = [
    ('admin', 'Admin'),
    ('delivery', 'Delivery'),
    ('user', 'User')
]

STATE_CHOICES = [
    ('Maharashtra', 'Maharashtra'),
    ('Karnataka', 'Karnataka'),
    ('Delhi', 'Delhi'),
    ('Tamil Nadu', 'Tamil Nadu'),
]

CITY_CHOICES = [
    ('Mumbai', 'Mumbai'),
    ('Pune', 'Pune'),
    ('Bangalore', 'Bangalore'),
    ('Chennai', 'Chennai'),
    ('New Delhi', 'New Delhi'),
]


class User(AbstractUser):
    email = models.EmailField(null=False)
    role=models.CharField(max_length=20,choices=ROLECHOICE,default='user')
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    state = models.CharField(max_length=100, choices=STATE_CHOICES, blank=True, null=True)
    city = models.CharField(max_length=100, choices=CITY_CHOICES, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    groups = models.ManyToManyField(
        'auth.Group',
        related_name='custom_user_set',
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='custom_user_set',
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions',
    )
        
    class Meta:
        db_table = 'accounts_user'
    
    def __str__(self):
        return self.email if self.email else self.username
    

class OTP(models.Model):
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = 'otp'
        ordering = ['-created_at']

    def __str__(self):
        return f"OTP for {self.email}"

    @staticmethod
    def generate_otp():
        return str(random.randint(100000, 999999))

    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at

    def save(self, *args, **kwargs):
        if not self.otp:
            self.otp = self.generate_otp()
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=10)
        super().save(*args, **kwargs)
