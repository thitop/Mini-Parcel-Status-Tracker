class AppError(Exception):
    """Domain error that the API turns into {"error": {"code", "message"}}."""

    status_code = 500
    code = "INTERNAL_ERROR"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ParcelNotFound(AppError):
    status_code = 404
    code = "PARCEL_NOT_FOUND"

    def __init__(self, parcel_id: int):
        super().__init__(f"Parcel {parcel_id} not found")


class DuplicateTrackingNumber(AppError):
    """Raised by the repository; the service retries with a new number."""

    status_code = 409
    code = "DUPLICATE_TRACKING_NUMBER"

    def __init__(self, tracking_number: str):
        super().__init__(f"Tracking number {tracking_number} already exists")


class TrackingNumberGenerationFailed(AppError):
    status_code = 500
    code = "TRACKING_NUMBER_GENERATION_FAILED"

    def __init__(self):
        super().__init__("Could not generate a unique tracking number. Please try again.")


class InvalidStatusTransition(AppError):
    status_code = 409
    code = "INVALID_STATUS_TRANSITION"
