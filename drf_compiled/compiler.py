from __future__ import annotations

from typing import Any

from rest_framework import serializers

from drf_compiled.exceptions import UnsupportedSchemaError
from drf_compiled.schema import ColumnSpec, CompiledSchema, FieldKind, NestedSpec


def _make_getter(source: str) -> Any:
    parts = source.split(".")

    def getter(instance: Any) -> Any:
        value = instance
        for part in parts:
            value = getattr(value, part)
        return value

    return getter


def _leaf_kind(field: serializers.Field) -> FieldKind:
    if isinstance(field, serializers.BooleanField):
        return "bool"
    if isinstance(field, serializers.IntegerField):
        return "int"
    if isinstance(field, (serializers.DecimalField, serializers.FloatField)):
        return "decimal"
    if isinstance(field, (serializers.CharField, serializers.EmailField, serializers.SlugField)):
        return "str"
    raise UnsupportedSchemaError(f"unsupported leaf field: {field.__class__.__name__}")


def _compile_nested(name: str, field: serializers.BaseSerializer) -> tuple[NestedSpec, dict[str, Any]]:
    if not field.read_only:
        raise UnsupportedSchemaError(f"nested serializer '{name}' must be read_only for compiled output")

    nested_columns: list[ColumnSpec] = []
    nested_output: list[dict[str, Any]] = []
    prefix = f"{name}."

    for nested_name, nested_field in field.fields.items():
        if isinstance(nested_field, serializers.SerializerMethodField):
            raise UnsupportedSchemaError(f"SerializerMethodField '{nested_name}' is not supported")
        if isinstance(nested_field, serializers.BaseSerializer):
            raise UnsupportedSchemaError(f"deeply nested serializer '{name}.{nested_name}' is not supported")

        source = nested_field.source or nested_name
        column_key = f"{prefix}{nested_name}"
        nested_columns.append(
            ColumnSpec(
                key=column_key,
                kind=_leaf_kind(nested_field),
                getter=_make_getter(source),
            ),
        )
        nested_output.append({"key": nested_name, "column": column_key})

    getter_source = field.source or name
    nested_spec = NestedSpec(
        name=name,
        getter=_make_getter(getter_source),
        columns=tuple(nested_columns),
    )
    return nested_spec, {"key": name, "nested": nested_output}


def compile_serializer_schema(serializer_cls: type[serializers.Serializer]) -> CompiledSchema:
    serializer = serializer_cls()
    columns: list[ColumnSpec] = []
    nested: list[NestedSpec] = []
    output_schema: list[dict[str, Any]] = []

    for name, field in serializer.fields.items():
        if isinstance(field, serializers.SerializerMethodField):
            raise UnsupportedSchemaError(f"SerializerMethodField '{name}' is not supported")
        if isinstance(field, serializers.BaseSerializer):
            nested_spec, output_node = _compile_nested(name, field)
            nested.append(nested_spec)
            output_schema.append(output_node)
            continue
        if field.write_only:
            continue

        source = field.source or name
        columns.append(
            ColumnSpec(
                key=name,
                kind=_leaf_kind(field),
                getter=_make_getter(source),
            ),
        )
        output_schema.append({"key": name, "column": name})

    return CompiledSchema(
        columns=tuple(columns),
        nested=tuple(nested),
        output_schema=tuple(output_schema),
    )
