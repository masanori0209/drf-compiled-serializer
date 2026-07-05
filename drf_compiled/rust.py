from __future__ import annotations

from typing import Any


def serialize_columns(columns: dict[str, list[Any]], output_schema: list[dict[str, Any]]) -> list[dict[str, Any]]:
    try:
        import drf_compiled_rust
    except ModuleNotFoundError as exc:
        from drf_compiled.exceptions import RustExtensionMissingError

        raise RustExtensionMissingError(
            "drf_compiled_rust is not built. Install with maturin/pip install -e .",
        ) from exc

    return drf_compiled_rust.serialize_columns(columns, output_schema)


def serialize_columns_to_json(
    columns: dict[str, list[Any]],
    output_schema: list[dict[str, Any]],
) -> bytes:
    try:
        import drf_compiled_rust
    except ModuleNotFoundError as exc:
        from drf_compiled.exceptions import RustExtensionMissingError

        raise RustExtensionMissingError(
            "drf_compiled_rust is not built. Install with maturin/pip install -e .",
        ) from exc

    return drf_compiled_rust.serialize_columns_to_json(columns, output_schema)
