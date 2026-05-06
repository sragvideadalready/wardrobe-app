"""
BackgroundRemovalService — wraps the remove.bg cloud API.

Per updated user instruction: background removal is now performed via
the remove.bg REST API (https://api.remove.bg/v1.0/removebg) instead of
the local rembg library. This requires the `requests` package and a
valid remove.bg API key. Unlike the previous rembg-based implementation,
this now requires network access on *every* call, not just a one-time
model download — removal happens server-side on remove.bg's infrastructure.

The API key is read from the REMOVEBG_API_KEY environment variable by
default, or can be passed explicitly to the constructor.

This service distinguishes two failure modes so callers (the QThread
worker) can report a clear, specific message rather than a generic error:
- ModelUnavailableError: the remove.bg service could not be reached or
  is temporarily unable to serve the request (network failure, timeout,
  DNS failure, or a 429/5xx response from the API). Kept under this name
  for compatibility with the rest of the pipeline (ImagePipelineService
  imports it by this name) even though there's no local "model" anymore
  — here it means "the remote background-removal service is unavailable
  right now, this may be transient."
- BackgroundRemovalError: any other failure, including a missing/invalid
  API key (401/403), a bad request (400), insufficient credits, or a
  malformed response.
"""

from __future__ import annotations

import io
import os

import requests
from PIL import Image

REMOVEBG_ENDPOINT = "https://api.remove.bg/v1.0/removebg"

# Status codes treated as "service temporarily unavailable" rather than
# a hard/configuration failure — worth a retry later.
_TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


class BackgroundRemovalError(Exception):
    """Generic background removal failure (not connectivity-related)."""


class ModelUnavailableError(BackgroundRemovalError):
    """
    Raised when the remove.bg API could not be reached — network is
    down, DNS resolution failed, the request timed out, or the API
    returned a server-side error (5xx) or rate-limit response (429).
    """


class BackgroundRemovalService:
    """Thin wrapper around the remove.bg REST API, run synchronously (the
    caller is responsible for executing this off the UI thread, e.g.
    inside the ImagePipelineWorker QThread)."""

    def __init__(self, api_key: str | None = None, timeout: float = 30.0) -> None:
        """
        api_key: remove.bg API key. Falls back to the REMOVEBG_API_KEY
            environment variable if not provided.
        timeout: request timeout in seconds for the remove.bg call.
        """
        self._api_key = api_key or os.environ.get("REMOVEBG_API_KEY")
        self._timeout = timeout

    def remove_background(self, image: Image.Image) -> Image.Image:
        """
        Remove the background from `image`, returning a new RGBA image
        with transparency. Raises ModelUnavailableError if the remove.bg
        service is unreachable or temporarily unavailable, or
        BackgroundRemovalError for any other processing failure
        (including a missing/invalid API key). Never crashes the caller
        — always raises a catchable, specific exception.
        """
        if not self._api_key:
            raise BackgroundRemovalError(
                "No remove.bg API key configured. Set the REMOVEBG_API_KEY "
                "environment variable, or pass api_key= to "
                "BackgroundRemovalService()."
            )

        buffer = io.BytesIO()
        image.convert("RGB").save(buffer, format="PNG")
        buffer.seek(0)

        try:
            response = requests.post(
                REMOVEBG_ENDPOINT,
                files={"image_file": ("image.png", buffer, "image/png")},
                data={"size": "auto"},
                headers={"X-Api-Key": self._api_key},
                timeout=self._timeout,
            )
        except requests.exceptions.RequestException as exc:
            # Covers connection errors, DNS failures, timeouts, etc.
            raise ModelUnavailableError(
                "Could not reach the remove.bg background-removal service. "
                "Please check your internet connection and try again."
            ) from exc

        if response.status_code == requests.codes.ok:
            try:
                result_image = Image.open(io.BytesIO(response.content)).convert("RGBA")
            except Exception as exc:  # noqa: BLE001
                raise BackgroundRemovalError(
                    f"Background removal produced an invalid image: {exc}"
                ) from exc
            return result_image

        if response.status_code in _TRANSIENT_STATUS_CODES:
            raise ModelUnavailableError(
                f"The remove.bg service is temporarily unavailable "
                f"(HTTP {response.status_code}). Please try again shortly."
            )

        # 400 (bad request), 401/403 (bad API key), 402 (out of credits),
        # or anything else unexpected — a real, non-transient failure.
        raise BackgroundRemovalError(
            f"Background removal failed: HTTP {response.status_code} — {response.text}"
        )