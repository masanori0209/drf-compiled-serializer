class UnsupportedSchemaError(Exception):
    """Raised when a serializer uses fields the compiled fast path cannot handle."""


class RustExtensionMissingError(RuntimeError):
    """Raised when the PyO3 extension is not built."""
