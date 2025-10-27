from rest_framework import serializers
from .models import Cart, CartItem
from books.models import Book


class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ['id', 'title', 'price', 'cover_image']



class CartItemSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    book_id = serializers.IntegerField(write_only=True)
    subtotal = serializers.ReadOnlyField()
    is_in_stock = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ['id', 'book', 'book_id', 'quantity', 'subtotal', 'is_in_stock']

    def get_is_in_stock(self, obj):
        return obj.book.stock_quantity >= obj.quantity

    def validate(self, data):
        book_id = data.get("book_id") or self.instance.book_id
        quantity = data.get("quantity") or self.instance.quantity

        from books.models import Book
        book = Book.objects.get(id=book_id)

        if quantity > book.stock_quantity:
            raise serializers.ValidationError(
                f"Only {book.stock_quantity} items available in stock!"
            )

        return data



class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.ReadOnlyField()
    total_items = serializers.ReadOnlyField()

    class Meta:
        model = Cart
        fields = ['id', 'items', 'total_price', 'total_items']
