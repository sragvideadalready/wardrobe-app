"""
ImagePipelineService — orchestrates the full image processing pipeline,
per architecture Section 6.13:

    Original Image -> store original permanently -> Background Removal
    -> transparent PNG -> center on transparent canvas (aspect ratio
    preserved, consistent scale) -> generate thumbnail -> save processed
    images -> return file paths.

Background removal is now performed via the remove.bg cloud API (see
BackgroundRemovalService) rather than the local rembg library. This
module's orchestration logic is unaffected by that change — it only
depends on BackgroundRemovalService.remove_background()'s interface,
not its implementation.

If background removal fails: the original image is kept (it was already
saved before removal was attempted), the error is reported, and retry is
available later — the original is never lost regardless of how
background removal fails.

ImagePipelineWorker (QThread subclass) runs run_pipeline() off the UI
thread, per "Executed inside a QThread worker so the UI never freezes
during background removal." Emits Qt signals only (no UI/widget code
here) — this module has zero knowledge of any page or dialog; Milestone 9
is responsible for connecting these signals to real UI.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QThread, Signal

from models.enums import BackgroundRemovalStatus
from services.background_removal_service import (
    BackgroundRemovalError,
    BackgroundRemovalService,
    ModelUnavailableError,
)
from utils.file_utils import save_original, save_processed, save_thumbnail
from utils.image_utils import center_on_transparent_canvas, generate_thumbnail


@dataclass
class PipelineResult:
    """
    Outcome of running the pipeline once. status reflects
    BackgroundRemovalStatus exactly as stored in clothing_items
    (Milestone 9 is responsible for actually persisting it).

    original_path is always set on success. processed_path and
    thumbnail_path are set only when status is SUCCESS — on FAILED,
    the original is preserved and processed/thumbnail remain None,
    matching "if background removal fails: the original image is kept."
    """

    original_path: Path
    processed_path: Path | None
    thumbnail_path: Path | None
    status: BackgroundRemovalStatus
    error_message: str | None = None


class ImagePipelineService:
    """
    Pure orchestration: store original, run background removal, center +
    scale, generate thumbnail, save outputs, return paths. Callable
    synchronously (e.g. from a test script) or from inside
    ImagePipelineWorker's QThread.run().
    """

    def __init__(self, background_removal_service: BackgroundRemovalService | None = None) -> None:
        self._background_removal_service = background_removal_service or BackgroundRemovalService()

    def run_pipeline(self, source_image_path: str | Path) -> PipelineResult:
        # Step 1: store original permanently, never overwritten by any
        # later step in this method.
        original_path = save_original(source_image_path)

        # Step 2: background removal (now a remove.bg API call). If this
        # fails for any reason, the original (already saved above) is
        # preserved untouched, and we return a FAILED result with no
        # processed/thumbnail paths.
        try:
            source_image = Image.open(original_path)
            removed_bg_image = self._background_removal_service.remove_background(source_image)
        except (BackgroundRemovalError, ModelUnavailableError) as exc:
            return PipelineResult(
                original_path=original_path,
                processed_path=None,
                thumbnail_path=None,
                status=BackgroundRemovalStatus.FAILED,
                error_message=str(exc),
            )
        except Exception as exc:  # noqa: BLE001 - guard against any other unexpected failure
            return PipelineResult(
                original_path=original_path,
                processed_path=None,
                thumbnail_path=None,
                status=BackgroundRemovalStatus.FAILED,
                error_message=f"Unexpected error during background removal: {exc}",
            )

        # Step 3: center on a transparent canvas, aspect ratio preserved,
        # consistent scale — per Section 6.13.
        centered_image = center_on_transparent_canvas(removed_bg_image)

        # Step 4: generate thumbnail from the centered/scaled result.
        thumbnail_image = generate_thumbnail(centered_image)

        # Step 5: save processed + thumbnail outputs.
        processed_path = save_processed(centered_image)
        thumbnail_path = save_thumbnail(thumbnail_image)

        # Step 6: return all three paths.
        return PipelineResult(
            original_path=original_path,
            processed_path=processed_path,
            thumbnail_path=thumbnail_path,
            status=BackgroundRemovalStatus.SUCCESS,
            error_message=None,
        )


class ImagePipelineWorker(QThread):
    """
    Runs ImagePipelineService.run_pipeline() on a background thread, so
    the UI thread is never blocked during background removal — per
    Section 6.13's explicit QThread requirement. This matters even more
    now that background removal is a network call to remove.bg rather
    than local inference.

    Signals:
        progress(str): human-readable stage description, for a future
            LoadingState message (e.g. "Removing background...").
        finished_successfully(PipelineResult): emitted on success.
        failed(str): emitted with a user-facing error message on failure.
            The original image is always preserved by this point (saved
            before background removal is attempted), so a retry can be
            offered without re-selecting the image.
    """

    progress = Signal(str)
    finished_successfully = Signal(object)  # emits PipelineResult
    failed = Signal(str)

    def __init__(self, source_image_path: str | Path, parent=None) -> None:
        super().__init__(parent)
        self._source_image_path = source_image_path
        self._service = ImagePipelineService()

    def run(self) -> None:
        """
        Executes on the worker thread (Qt calls this automatically via
        QThread.start()). Never raises — all failures are caught and
        reported via the `failed` signal so the UI thread is never left
        waiting on an unhandled exception.
        """
        try:
            self.progress.emit("Saving original image...")
            self.progress.emit("Removing background...")
            result = self._service.run_pipeline(self._source_image_path)
        except Exception as exc:  # noqa: BLE001 - absolute last-resort guard
            self.failed.emit(f"Unexpected pipeline error: {exc}")
            return

        if result.status == BackgroundRemovalStatus.SUCCESS:
            self.progress.emit("Done.")
            self.finished_successfully.emit(result)
        else:
            self.failed.emit(result.error_message or "Background removal failed.")