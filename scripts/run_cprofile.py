#!/usr/bin/env python3
from __future__ import annotations

import argparse
import cProfile
import io
import os
import pstats
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bench.django_settings")

import django

django.setup()

from bench.runner import load_products, serialize_drf


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Profile DRF ModelSerializer list serialization")
    parser.add_argument("--products", type=int, default=5000)
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/profile-drf-serializer.txt"),
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    products = load_products(args.products)

    profiler = cProfile.Profile()
    profiler.enable()
    serialize_drf(products)
    profiler.disable()

    stream = io.StringIO()
    stats = pstats.Stats(profiler, stream=stream)
    stats.sort_stats("cumulative")
    stats.print_stats(args.top)

    report = stream.getvalue()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
