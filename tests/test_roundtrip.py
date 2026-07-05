from __future__ import annotations

import json
import os

import django
import pytest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bench.django_settings")
django.setup()


from bench.runner import (
    load_products,
    serialize_compiled,
    serialize_compiled_json,
    serialize_drf,
    serialize_drf_json,
)


@pytest.mark.django_db
def test_compiled_output_matches_drf() -> None:
    from django.core.management import call_command

    from bench.catalog.models import Category, Product

    call_command("migrate", run_syncdb=True, verbosity=0)
    category = Category.objects.create(name="books")
    Product.objects.create(name="item", sku="SKU-1", price="100.00", category=category)
    products = load_products(1)

    assert serialize_compiled(products) == serialize_drf(products)


@pytest.mark.django_db
def test_compiled_json_matches_drf_json() -> None:
    from django.core.management import call_command

    from bench.catalog.models import Category, Product

    call_command("migrate", run_syncdb=True, verbosity=0)
    category = Category.objects.create(name="books")
    Product.objects.create(name="item", sku="SKU-1", price="100.00", category=category)
    products = load_products(1)

    drf_json = serialize_drf_json(products)
    compiled_json = serialize_compiled_json(products)

    assert json.loads(compiled_json) == json.loads(drf_json)
