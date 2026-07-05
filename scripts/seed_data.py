#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bench.django_settings")

import django

django.setup()

from bench.catalog.models import Category, Product


def seed(products: int, categories: int) -> None:
    Product.objects.all().delete()
    Category.objects.all().delete()

    category_rows = [Category(name=f"category-{index:03d}") for index in range(categories)]
    Category.objects.bulk_create(category_rows)
    all_categories = list(Category.objects.order_by("id"))

    batch_size = 1000
    pending: list[Product] = []
    for index in range(products):
        category = all_categories[index % len(all_categories)]
        pending.append(
            Product(
                name=f"product-{index:06d}",
                sku=f"SKU-{index:08d}",
                price=f"{(index % 5000) + 99}.99",
                category=category,
            ),
        )
        if len(pending) >= batch_size:
            Product.objects.bulk_create(pending)
            pending.clear()
    if pending:
        Product.objects.bulk_create(pending)

    print(f"seeded categories={categories} products={products}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Seed SQLite data for drf-compiled-serializer benchmarks")
    parser.add_argument("--products", type=int, default=10000)
    parser.add_argument("--categories", type=int, default=50)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    from django.core.management import call_command

    call_command("migrate", run_syncdb=True, verbosity=0)
    seed(args.products, args.categories)


if __name__ == "__main__":
    main()
