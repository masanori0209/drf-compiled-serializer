from __future__ import annotations

from typing import Any, ClassVar

from rest_framework import serializers

from drf_compiled.compiler import compile_serializer_schema
from drf_compiled.exceptions import UnsupportedSchemaError
from drf_compiled.schema import CompiledSchema


class CompiledListSerializer(serializers.ListSerializer):
    def to_representation(self, data: Any) -> list[dict[str, Any]]:
        schema = self.child.__class__.get_compiled_schema()
        if schema is None:
            return super().to_representation(data)
        return schema.serialize_many(list(data))

    def render_json(self, data: Any) -> bytes:
        schema = self.child.__class__.get_compiled_schema()
        if schema is None:
            raise UnsupportedSchemaError("compiled schema is unavailable for render_json()")

        return schema.render_json(list(data))


class CompiledSerializerMixin:
    """Place first in the serializer MRO to enable compiled list serialization."""

    _compiled_schema: ClassVar[CompiledSchema | None] = None
    _compiled_schema_failed: ClassVar[bool] = False

    @classmethod
    def get_compiled_schema(cls) -> CompiledSchema | None:
        if cls._compiled_schema_failed:
            return None
        if cls._compiled_schema is None:
            try:
                cls._compiled_schema = compile_serializer_schema(cls)
            except UnsupportedSchemaError:
                cls._compiled_schema_failed = True
                return None
        return cls._compiled_schema

    @classmethod
    def render_list_json(cls, instances: list[Any]) -> bytes:
        schema = cls.get_compiled_schema()
        if schema is None:
            raise UnsupportedSchemaError("compiled schema is unavailable for render_list_json()")
        return schema.render_json(instances)

    @classmethod
    def many_init(cls, *args: Any, **kwargs: Any) -> serializers.BaseSerializer:
        if cls.get_compiled_schema() is None:
            return super().many_init(*args, **kwargs)

        list_kwargs = {"child": cls(*args, **kwargs)}
        for key in serializers.LIST_SERIALIZER_KWARGS:
            if key in kwargs:
                list_kwargs[key] = kwargs[key]
        return CompiledListSerializer(*args, **list_kwargs)
