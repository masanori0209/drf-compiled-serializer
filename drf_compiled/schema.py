from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal


FieldKind = Literal["int", "str", "decimal", "bool"]


@dataclass(frozen=True, slots=True)
class ColumnSpec:
    key: str
    kind: FieldKind
    getter: Callable[[Any], Any]

    def read(self, instance: Any) -> Any:
        value = self.getter(instance)
        if self.kind == "decimal":
            return str(value)
        if self.kind == "bool":
            return bool(value)
        return value


@dataclass(frozen=True, slots=True)
class NestedSpec:
    name: str
    getter: Callable[[Any], Any]
    columns: tuple[ColumnSpec, ...]


@dataclass(frozen=True, slots=True)
class CompiledSchema:
    columns: tuple[ColumnSpec, ...]
    nested: tuple[NestedSpec, ...]
    output_schema: tuple[dict[str, Any], ...]

    def extract_columns(self, instances: list[Any]) -> dict[str, list[Any]]:
        columnar: dict[str, list[Any]] = {column.key: [] for column in self.columns}
        for nested in self.nested:
            for column in nested.columns:
                columnar[column.key] = []

        for instance in instances:
            for column in self.columns:
                columnar[column.key].append(column.read(instance))
            for nested in self.nested:
                nested_instance = nested.getter(instance)
                for column in nested.columns:
                    columnar[column.key].append(column.read(nested_instance))

        return columnar

    def serialize_many(self, instances: list[Any]) -> list[dict[str, Any]]:
        from drf_compiled import rust

        columns = self.extract_columns(instances)
        return rust.serialize_columns(columns, list(self.output_schema))

    def render_json(self, instances: list[Any]) -> bytes:
        from drf_compiled import rust

        columns = self.extract_columns(instances)
        return rust.serialize_columns_to_json(columns, list(self.output_schema))
