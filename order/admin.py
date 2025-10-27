from django.contrib import admin
from .models import Order, OrderItem, OrderStatusLog, Coupon


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['book', 'quantity', 'price', 'subtotal']
    can_delete = False
    
    def subtotal(self, obj):
        return obj.subtotal
    subtotal.short_description = 'Subtotal'


class OrderStatusLogInline(admin.TabularInline):
    model = OrderStatusLog
    extra = 0
    readonly_fields = ['status', 'timestamp']
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user', 'status', 'total_amount', 'created_at']
    list_filter = ['status', 'created_at', 'updated_at']
    search_fields = ['order_number', 'user__email', 'shipping_phone']
    readonly_fields = ['order_number', 'user', 'total_amount', 'created_at', 'updated_at']
    inlines = [OrderItemInline, OrderStatusLogInline]
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'user', 'status', 'total_amount')
        }),
        ('Shipping Details', {
            'fields': ('shipping_address', 'shipping_city', 'shipping_state', 
                      'shipping_pincode', 'shipping_phone')
        }),
        ('Additional Info', {
            'fields': ('notes', 'created_at', 'updated_at')
        }),
    )
    
    def has_add_permission(self, request):
        # Don't allow adding orders from admin
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Don't allow deleting orders
        return False


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'book', 'quantity', 'price', 'subtotal_display']
    list_filter = ['order__status', 'order__created_at']
    search_fields = ['order__order_number', 'book__title']
    readonly_fields = ['order', 'book', 'quantity', 'price']
    
    def subtotal_display(self, obj):
        return obj.subtotal
    subtotal_display.short_description = 'Subtotal'
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrderStatusLog)
class OrderStatusLogAdmin(admin.ModelAdmin):
    list_display = ['order', 'status', 'timestamp']
    list_filter = ['status', 'timestamp']
    search_fields = ['order__order_number']
    readonly_fields = ['order', 'status', 'timestamp']
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_percent', 'for_first_user', 'min_amount', 
                   'upto_amount', 'valid_from', 'valid_to', 'active']
    list_filter = ['active', 'for_first_user', 'valid_from', 'valid_to']
    search_fields = ['code']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'discount_percent', 'active')
        }),
        ('Restrictions', {
            'fields': ('for_first_user', 'min_amount', 'upto_amount')
        }),
        ('Validity Period', {
            'fields': ('valid_from', 'valid_to')
        }),
    )
    
    def save_model(self, request, obj, form, change):
        # Ensure code is uppercase
        obj.code = obj.code.upper()
        super().save_model(request, obj, form, change)