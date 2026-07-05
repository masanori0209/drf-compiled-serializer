"""Compile DRF serializer fields once and batch-serialize list reads."""


from drf_compiled.compiler import compile_serializer_schema
from drf_compiled.exceptions import UnsupportedSchemaError
from drf_compiled.mixin import CompiledSerializerMixin
from drf_compiled.schema import CompiledSchema

__all__ = [
    "CompiledSchema",
    "CompiledSerializerMixin",
    "UnsupportedSchemaError",
    "compile_serializer_schema",
]

__version__ = "0.1.0"
