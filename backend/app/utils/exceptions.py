"""Custom exception hierarchy for METROFLOW."""


class MetroflowError(Exception):
    """Base exception for all METROFLOW domain and pipeline errors."""


class InvalidStationError(MetroflowError):
    """Raised when a station identifier or name cannot be resolved."""


class InvalidRouteError(MetroflowError):
    """Raised when a route request or path computation is invalid."""


class MissingDatasetError(MetroflowError):
    """Raised when a required raw or processed dataset file is missing."""


class DataValidationError(MetroflowError):
    """Raised when dataset schema or integrity validation fails."""


class DatabaseFailureError(MetroflowError):
    """Raised when a database operation or connection fails."""


class PredictionFailureError(MetroflowError):
    """Raised when ML training or inference fails."""


class OptimizationFailureError(MetroflowError):
    """Raised when frequency or schedule optimization fails."""
