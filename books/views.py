from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from .models import Category, Book, Wishlist, Author
from .serializers import (
    CategorySerializer, BookListSerializer, BookDetailSerializer,
    BookCreateUpdateSerializer, WishlistSerializer, WishlistCreateSerializer,
    AuthorSerializer
)
from cart.models import CartItem

class AuthorViewSet(viewsets.ModelViewSet):
    """ViewSet for Author CRUD operations"""
    
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']
    
    def get_permissions(self):
        """Public read, authenticated write"""
        if self.action in ['list', 'retrieve', 'books']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    @action(detail=True, methods=['get'])
    def books(self, request, pk=None):
        """Get all active books by this author"""
        author = self.get_object()
        books = Book.objects.filter(author=author, is_active=True)
        serializer = BookListSerializer(books, many=True)
        return Response({
            'author': AuthorSerializer(author).data,
            'book_count': books.count(),
            'books': serializer.data
        })


class CategoryViewSet(viewsets.ModelViewSet):    
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    
    def get_permissions(self):
        """Public read, admin write"""
        if self.action in ['list', 'retrieve', 'books']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAdminUser]
        return [permission() for permission in permission_classes]
    
    @action(detail=True, methods=['get'])
    def books(self, request, pk=None):
        """Get all active books in this category"""
        category = self.get_object()
        books = Book.objects.filter(category=category, is_active=True)
        
        min_price = request.query_params.get('min_price')
        max_price = request.query_params.get('max_price')
        
        if min_price:
            books = books.filter(price__gte=min_price)
        if max_price:
            books = books.filter(price__lte=max_price)
        
        serializer = BookListSerializer(books, many=True)
        return Response(serializer.data)


class BookViewSet(viewsets.ModelViewSet): 
    queryset = Book.objects.filter(is_active=True)
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'author', 'language', 'is_active']
    search_fields = ['title', 'author__name', 'isbn', 'description']
    ordering_fields = ['price', 'rating', 'created_at', 'title']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return BookListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return BookCreateUpdateSerializer
        else:
            return BookDetailSerializer
    
    def get_permissions(self):
        """Public read, admin write"""
        if self.action in ['list', 'retrieve', 'search', 'featured', 'filter_books']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAdminUser]
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        
        min_rating = self.request.query_params.get('min_rating')
        if min_rating:
            queryset = queryset.filter(rating__gte=min_rating)
        
        in_stock = self.request.query_params.get('in_stock')
        if in_stock and in_stock.lower() == 'true':
            queryset = queryset.filter(stock_quantity__gt=0)
        
        category_name = self.request.query_params.get('category_name')
        if category_name:
            queryset = queryset.filter(category__name=category_name)
        
        author_name = self.request.query_params.get('author_name')
        if author_name:
            queryset = queryset.filter(author__name__icontains=author_name)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        query = request.query_params.get('q', '')
        
        if not query:
            return Response({
                'detail': 'Please provide a search query using ?q=your_search_term'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        books = Book.objects.filter(
            Q(title__icontains=query) |
            Q(author__name__icontains=query) |
            Q(description__icontains=query) |
            Q(isbn__icontains=query)
        ).filter(is_active=True)
        
        category = request.query_params.get('category')
        if category:
            books = books.filter(category__name=category)
        
        min_price = request.query_params.get('min_price')
        max_price = request.query_params.get('max_price')
        
        if min_price:
            books = books.filter(price__gte=min_price)
        if max_price:
            books = books.filter(price__lte=max_price)
        
        serializer = BookListSerializer(books, many=True)
        return Response({
            'count': books.count(),
            'results': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        featured_books = Book.objects.filter(
            is_active=True,
            rating__gte=4.0
        ).order_by('-rating', '-created_at')[:10]
        
        serializer = BookListSerializer(featured_books, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def filter_books(self, request):
        books = self.get_queryset()
        serializer = BookListSerializer(books, many=True)
        
        return Response({
            'count': books.count(),
            'filters_applied': {
                'category': request.query_params.get('category'),
                'author_name': request.query_params.get('author_name'),
                'min_price': request.query_params.get('min_price'),
                'max_price': request.query_params.get('max_price'),
                'min_rating': request.query_params.get('min_rating'),
                'in_stock': request.query_params.get('in_stock'),
                'language': request.query_params.get('language'),
            },
            'results': serializer.data
        })
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def update_stock(self, request, pk=None):
        book = self.get_object()
        quantity = request.data.get('quantity')
        
        if quantity is None:
            return Response({
                'detail': 'Please provide quantity'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            quantity = int(quantity)
            if quantity < 0:
                raise ValueError("Quantity cannot be negative")
            
            book.stock_quantity = quantity
            book.save()
            
            return Response({
                'detail': 'Stock updated successfully',
                'book': BookDetailSerializer(book).data
            })
        except ValueError as e:
            return Response({
                'detail': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class WishlistViewSet(viewsets.ModelViewSet):
    serializer_class = WishlistSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Wishlist.objects.filter(user=self.request.user).select_related('book', 'book__category', 'book__author')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return WishlistCreateSerializer
        return WishlistSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            wishlist_item = serializer.save()
            return Response(
                WishlistSerializer(wishlist_item).data,
                status=status.HTTP_201_CREATED
            )
        except serializers.ValidationError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response({
            'detail': 'Book removed from wishlist'
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['post'])
    def add_book(self, request):
        book_id = request.data.get('book_id')
        
        if not book_id:
            return Response({
                'detail': 'book_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            book = Book.objects.get(id=book_id, is_active=True)
        except Book.DoesNotExist:
            return Response({
                'detail': 'Book not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        wishlist_item, created = Wishlist.objects.get_or_create(
            user=request.user,
            book=book
        )
        
        if created:
            return Response(
                WishlistSerializer(wishlist_item).data,
                status=status.HTTP_201_CREATED
            )
        else:
            return Response({
                'detail': 'Book already in wishlist'
            }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['delete'])
    def remove_book(self, request):
        book_id = request.query_params.get('book_id')
        
        if not book_id:
            return Response({
                'detail': 'book_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            wishlist_item = Wishlist.objects.get(
                user=request.user,
                book_id=book_id
            )
            wishlist_item.delete()
            return Response({
                'detail': 'Book removed from wishlist'
            }, status=status.HTTP_200_OK)
        except Wishlist.DoesNotExist:
            return Response({
                'detail': 'Book not found in wishlist'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['delete'])
    def clear(self, request):
        count = Wishlist.objects.filter(cart_user=request.user).count()
        Wishlist.objects.filter(user=request.user).delete()
        
        return Response({
            'detail': f'Cleared {count} items from wishlist'
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def count(self, request):
        count = Wishlist.objects.filter(user=request.user).count()
        cart_count = CartItem.objects.filter(cart__user=request.user).count()

        return Response({
            'count': count,
            'cart_count': cart_count
        })
    
    