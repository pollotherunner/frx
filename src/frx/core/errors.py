class FrxError(Exception):
    """Base class for user-facing errors."""


class ValidationError(FrxError):
    """The user selected something that cannot be used."""


class OperationError(FrxError):
    """An install/uninstall operation failed."""
