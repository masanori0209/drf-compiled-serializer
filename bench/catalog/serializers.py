from rest_framework import serializers

from bench.catalog.models import Category, Product
from drf_compiled import CompiledSerializerMixin


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class ProductListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "sku", "price", "category"]


class CompiledProductListSerializer(CompiledSerializerMixin, ProductListSerializer):
    pass
