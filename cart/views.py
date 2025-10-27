from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer
from books.models import Book


class CartViewSet(viewsets.ViewSet):
    """Cart View with Full CRUD Features"""
        
    permission_classes = [IsAuthenticated]

    def get_cart(self):
        cart, created = Cart.objects.get_or_create(user=self.request.user)
        return cart

    def list(self, request):
        cart = self.get_cart()
        serializer = CartSerializer(cart)
        return Response(serializer.data)

    def create(self, request):
        """Add or Update Cart Item"""
        cart = self.get_cart()
        serializer = CartItemSerializer(data=request.data)

        if serializer.is_valid():
            book_id = serializer.validated_data['book_id']
            quantity = serializer.validated_data.get('quantity', 1)

            try:
                book = Book.objects.get(id=book_id)
            except Book.DoesNotExist:
                return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

            cart_item, created = CartItem.objects.get_or_create(cart=cart, book=book)
            cart_item.quantity = quantity
            cart_item.save()

            return Response(
                {"message": "Item added/updated successfully", "cart": CartSerializer(cart).data},
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, pk=None):
        """Remove a specific item from cart"""
        cart = self.get_cart()
        item = get_object_or_404(CartItem, id=pk, cart=cart)
        item.delete()

        return Response(
            {"message": "Item removed", "cart": CartSerializer(cart).data},
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['delete'])
    def clear(self, request):
        """Clear complete cart"""
        cart = self.get_cart()
        cart.items.all().delete()

        return Response(
            {"message": "Cart cleared successfully"},
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['patch'])
    def increase(self, request):
        """Increase item quantity by book_id"""
        return self._change_quantity(request, increase=True)

    @action(detail=False, methods=['patch'])
    def decrease(self, request):
        """Decrease item quantity by book_id"""
        return self._change_quantity(request, increase=False)

    def _change_quantity(self, request, increase=True):
        cart = self.get_cart()
        book_id = request.data.get("book_id")

        if not book_id:
            return Response({"error": "book_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            item = CartItem.objects.get(cart=cart, book_id=book_id)
        except CartItem.DoesNotExist:
            return Response({"error": "Item not in cart"}, status=status.HTTP_404_NOT_FOUND)

        if increase:
            item.quantity += 1
        else:
            item.quantity -= 1
            if item.quantity < 1:
                item.delete()
                return Response({"message": "Item removed", "cart": CartSerializer(cart).data})

        item.save()
        return Response({"message": "Quantity updated", "cart": CartSerializer(cart).data})
