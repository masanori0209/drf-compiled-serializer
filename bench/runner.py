from __future__ import annotations

import json
from typing import Any

from django.db.models import F
from rest_framework.renderers import JSONRenderer

from bench.catalog.models import Product
from bench.catalog.serializers import CompiledProductListSerializer, ProductListSerializer


def load_products(limit: int) -> list[Any]:
    return list(
        Product.objects.select_related("category").order_by("id")[:limit],
    )


def serialize_drf(products: list[Any]) -> list[dict[str, Any]]:
    return ProductListSerializer(products, many=True).data


def serialize_compiled(products: list[Any]) -> list[dict[str, Any]]:
    return CompiledProductListSerializer(products, many=True).data


def serialize_drf_json(products: list[Any]) -> bytes:
    payload = serialize_drf(products)
    return JSONRenderer().render(payload)


def serialize_compiled_json(products: list[Any]) -> bytes:
    return CompiledProductListSerializer.render_list_json(products)


def serialize_compiled_dict_json(products: list[Any]) -> bytes:
    payload = serialize_compiled(products)
    return JSONRenderer().render(payload)


def serialize_python(products: list[Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for product in products:
        category = product.category
        rows.append(
            {
                "id": product.id,
                "name": product.name,
                "sku": product.sku,
                "price": str(product.price),
                "category": {
                    "id": category.id,
                    "name": category.name,
                },
            },
        )
    return rows


def serialize_python_json(products: list[Any]) -> bytes:
    return json.dumps(serialize_python(products), ensure_ascii=False).encode("utf-8")


def serialize_values(limit: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in (
        Product.objects.select_related("category")
        .order_by("id")
        .values(
            "id",
            "name",
            "sku",
            "price",
            nested_category_id=F("category__id"),
            nested_category_name=F("category__name"),
        )[:limit]
    ):
        rows.append(
            {
                "id": row["id"],
                "name": row["name"],
                "sku": row["sku"],
                "price": str(row["price"]),
                "category": {
                    "id": row["nested_category_id"],
                    "name": row["nested_category_name"],
                },
            },
        )
    return rows
