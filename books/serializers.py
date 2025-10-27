from rest_framework import serializers
from .models import Category, Book, Wishlist, Author
from accounts.models import User


class AuthorSerializer(serializers.ModelSerializer):
    """Serializer for Author model"""
    
    book_count = serializers.SerializerMethodField()
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)
    
    class Meta:
        model = Author
        fields = ['id', 'name', 'created_at', 'created_by', 'created_by_email', 'book_count']
        read_only_fields = ['id', 'created_at', 'created_by', 'created_by_email']
    
    def get_book_count(self, obj):
        """Get count of books by this author"""
        return obj.books.filter(is_active=True).count()
    
    def create(self, validated_data):
        """Override create to set created_by from request"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
        return super().create(validated_data)


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for Category model"""
    
    book_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'icon', 'description', 'book_count', 'created_at']
        read_only_fields = ['id', 'created_at', 'book_count']
    
    def get_book_count(self, obj):
        """Get count of active books in this category"""
        return obj.books.filter(is_active=True).count()


class BookListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for book listings"""
    
    category_name = serializers.CharField(source='category.get_name_display', read_only=True)
    author_name = serializers.CharField(source='author.name', read_only=True)
    is_in_stock = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'author_name', 'price', 'rating', 
            'cover_image', 'category_name', 'is_in_stock',
            'stock_quantity'
        ]
        read_only_fields = ['id', 'author_name']


class BookDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for single book view"""
    
    category_name = serializers.CharField(source='category.get_name_display', read_only=True)
    category_details = CategorySerializer(source='category', read_only=True)
    author_name = serializers.CharField(source='author.name', read_only=True)
    author_details = AuthorSerializer(source='author', read_only=True)
    is_in_stock = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'author_name', 'author_details',
            'isbn', 'description', 'price', 'stock_quantity', 
            'category', 'category_name', 'category_details', 
            'cover_image', 'publisher', 'publication_date', 
            'pages', 'language', 'rating', 'is_active', 
            'is_in_stock', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_in_stock', 
                           'author_name', 'author_details']


class BookCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating books (admin only)"""
    
    # Accept either author_id or author_name
    author_id = serializers.IntegerField(write_only=True, required=False)
    author_name = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = Book
        fields = [
            'title', 'author_id', 'author_name', 'isbn', 'description', 
            'price', 'stock_quantity', 'category', 'cover_image', 
            'publisher', 'publication_date', 'pages', 'language', 
            'rating', 'is_active'
        ]
    
    def validate(self, attrs):
        """Validate that either author_id or author_name is provided"""
        author_id = attrs.get('author_id')
        author_name = attrs.get('author_name')
        
        if not author_id and not author_name:
            raise serializers.ValidationError({
                'author': 'Either author_id or author_name must be provided.'
            })
        
        if author_id and author_name:
            raise serializers.ValidationError({
                'author': 'Provide either author_id or author_name, not both.'
            })
        
        # Handle author_id - verify it exists
        if author_id:
            try:
                author = Author.objects.get(id=author_id)
                attrs['author'] = author
            except Author.DoesNotExist:
                raise serializers.ValidationError({
                    'author_id': 'Author with this ID does not exist.'
                })
        
        # Handle author_name - get or create
        if author_name:
            author, created = Author.objects.get_or_create(
                name=author_name.strip(),
                defaults={'created_by': self.context['request'].user}
            )
            attrs['author'] = author
        
        # Remove the temporary fields
        attrs.pop('author_id', None)
        attrs.pop('author_name', None)
        
        return attrs
    
    def validate_isbn(self, value):
        """Validate ISBN is unique for create, or unique except current instance for update"""
        instance = self.instance
        if instance:
            if Book.objects.exclude(pk=instance.pk).filter(isbn=value).exists():
                raise serializers.ValidationError("A book with this ISBN already exists.")
        else:
            if Book.objects.filter(isbn=value).exists():
                raise serializers.ValidationError("A book with this ISBN already exists.")
        return value
    
    def validate_price(self, value):
        """Validate price is positive"""
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0.")
        return value
    
    def validate_stock_quantity(self, value):
        """Validate stock quantity is non-negative"""
        if value < 0:
            raise serializers.ValidationError("Stock quantity cannot be negative.")
        return value


class WishlistSerializer(serializers.ModelSerializer):
    """Serializer for Wishlist with book details"""
    
    book_details = BookListSerializer(source='book', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    
    class Meta:
        model = Wishlist
        fields = ['id', 'user', 'book', 'book_details', 'user_email', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']
    
    def create(self, validated_data):
        """Override create to handle user from request context"""
        user = self.context['request'].user
        validated_data['user'] = user
        
        # Check if already in wishlist
        book = validated_data.get('book')
        if Wishlist.objects.filter(user=user, book=book).exists():
            raise serializers.ValidationError({
                'detail': 'This book is already in your wishlist.'
            })
        
        return super().create(validated_data)


class WishlistCreateSerializer(serializers.Serializer):
    """Simple serializer for adding books to wishlist"""
    
    book_id = serializers.IntegerField()
    
    def validate_book_id(self, value):
        """Validate book exists and is active"""
        try:
            book = Book.objects.get(id=value, is_active=True)
        except Book.DoesNotExist:
            raise serializers.ValidationError("Book not found or inactive.")
        return value
    
    def create(self, validated_data):
        """Create wishlist entry"""
        user = self.context['request'].user
        book_id = validated_data['book_id']
        book = Book.objects.get(id=book_id)
        
        # Check if already exists
        wishlist, created = Wishlist.objects.get_or_create(user=user, book=book)
        
        if not created:
            raise serializers.ValidationError({
                'detail': 'This book is already in your wishlist.'
            })
        
        return wishlist


class BookMinimalSerializer(serializers.ModelSerializer):
    """Minimal book info for nested serialization"""
    
    author_name = serializers.CharField(source='author.name', read_only=True)
    
    class Meta:
        model = Book
        fields = ['id', 'title', 'author_name', 'price', 'cover_image']

        