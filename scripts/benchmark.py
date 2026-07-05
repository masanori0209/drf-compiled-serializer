#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bench.django_settings")

import django

django.setup()

from bench.runner import (
    load_products,
    serialize_compiled,
    serialize_compiled_dict_json,
    serialize_compiled_json,
    serialize_drf,
    serialize_drf_json,
    serialize_python,
    serialize_python_json,
)


def bench(label: str, fn, rounds: int) -> tuple[str, list[float]]:
    timings: list[float] = []
    for _ in range(rounds):
        start = time.perf_counter()
        fn()
        timings.append(time.perf_counter() - start)
    line = (
        f"{label}: "
        f"median={statistics.median(timings):.4f}s "
        f"min={min(timings):.4f}s max={max(timings):.4f}s"
    )
    return line, timings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Benchmark DRF vs drf-compiled-serializer")
    parser.add_argument("--products", type=int, default=5000)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/benchmark.txt"),
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    products = load_products(args.products)

    lines = [f"products={args.products} rounds={args.rounds}", "", "[dict serialization]"]

    drf_line, drf_timings = bench("drf_modelserializer", lambda: serialize_drf(products), args.rounds)
    lines.append(drf_line)

    compiled_line, compiled_timings = bench(
        "drf_compiled_list_dict",
        lambda: serialize_compiled(products),
        args.rounds,
    )
    lines.append(compiled_line)

    py_line, py_timings = bench("python_manual_dict", lambda: serialize_python(products), args.rounds)
    lines.append(py_line)

    drf_median = statistics.median(drf_timings)
    compiled_median = statistics.median(compiled_timings)
    py_median = statistics.median(py_timings)
    lines.append(f"drf_vs_compiled_dict_median_speedup={drf_median / compiled_median:.2f}x")

    lines.extend(["", "[json bytes e2e]"])

    drf_json_line, drf_json_timings = bench(
        "drf_data_plus_json_renderer",
        lambda: serialize_drf_json(products),
        args.rounds,
    )
    lines.append(drf_json_line)

    compiled_dict_json_line, compiled_dict_json_timings = bench(
        "compiled_dict_plus_json_renderer",
        lambda: serialize_compiled_dict_json(products),
        args.rounds,
    )
    lines.append(compiled_dict_json_line)

    compiled_json_line, compiled_json_timings = bench(
        "compiled_render_json_bytes",
        lambda: serialize_compiled_json(products),
        args.rounds,
    )
    lines.append(compiled_json_line)

    manual_json_line, manual_json_timings = bench(
        "python_manual_plus_stdlib_json",
        lambda: serialize_python_json(products),
        args.rounds,
    )
    lines.append(manual_json_line)

    drf_json_median = statistics.median(drf_json_timings)
    compiled_json_median = statistics.median(compiled_json_timings)
    manual_json_median = statistics.median(manual_json_timings)
    lines.append(f"drf_json_vs_compiled_json_median_speedup={drf_json_median / compiled_json_median:.2f}x")
    lines.append(
        f"compiled_json_vs_manual_json_median_speedup={compiled_json_median / manual_json_median:.2f}x",
    )

    report = "\n".join(lines) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
