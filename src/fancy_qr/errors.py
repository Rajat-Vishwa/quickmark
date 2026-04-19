from __future__ import annotations


class QRVersionSelectionError(ValueError):
    def __init__(self, requested_version: int, proposed_version: int | None = None) -> None:
        self.requested_version = requested_version
        self.proposed_version = proposed_version
        if proposed_version is None:
            message = (
                f"Selected QR version {requested_version} is too small for this URL. "
                "Choose a bigger QR version or shorten the URL."
            )
        else:
            message = (
                f"Selected QR version {requested_version} is too small for this URL. "
                f"Suggested minimum version: {proposed_version}. Choose a bigger QR version or shorten the URL."
            )
        super().__init__(message)
