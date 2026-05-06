"""
ClothingService — business logic for creating and managing clothing items.

Introduced in Milestone 9 because genuine business logic now exists:
- Input validation (required fields, image readability)
- Image pipeline orchestration (ImagePipelineService)
- Persistence workflow (ClothingRepository)
- Failure recovery: if background removal fails, item is still saved using
  the original image with background_removal_status=FAILED, preserving the
  original and allowing future retry (Milestone 10+)

Per architecture Section 3 (Layer Rules): Services sit above Repositories
and below UI. Pages and dialogs call this service; they never access
ClothingRepository or ImagePipelineService directly for business operations.

No Qt widgets here — this class is pure business logic and is independently
testable without a running QApplication (except for the async pipeline path,
which requires QThread and therefore a QApplication instance).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from models.clothing_item import ClothingItem
from models.enums import BackgroundRemovalStatus
from repositories.clothing_repository import ClothingRepository
from services.image_pipeline_service import ImagePipelineService, PipelineResult


@dataclass
class AddClothingData:
    """
    All user-supplied data for creating a new clothing item.
    category_id is injected by the shell (from CategoryDetailPage context)
    — the user never selects it manually, per Section 6.14.
    """
    category_id: int
    name: str
    image_path: str
    brand: str = ""
    color: str = ""
    price_text: str = ""     # raw string from the form; converted here
    size: str = ""
    purchase_date: str = ""
    notes: str = ""


@dataclass
class EditClothingData:
    """
    User-supplied data for editing an existing clothing item.
    new_image_path is optional — if None (or unchanged from the existing
    item), the pipeline is not re-run and the existing image paths are
    preserved. category_id is not editable per the architecture.
    """
    item_id: int
    name: str
    brand: str = ""
    color: str = ""
    price_text: str = ""
    size: str = ""
    purchase_date: str = ""
    notes: str = ""
    new_image_path: str | None = None  # None = keep existing image


@dataclass
class ValidationError:
    field: str
    message: str


class ClothingService:
    """
    Orchestrates the Add Clothing workflow end-to-end.

    Used by EditClothingPage — the page passes AddClothingData to
    create_clothing_item_sync() and gets back either a new item id
    (success) or a ValidationError / exception (failure path).
    """

    def __init__(
        self,
        repository: ClothingRepository,
        pipeline_service: ImagePipelineService | None = None,
    ) -> None:
        self._repository = repository
        self._pipeline_service = pipeline_service or ImagePipelineService()

    def validate(self, data: AddClothingData) -> list[ValidationError]:
        """
        Validate AddClothingData synchronously. Returns a list of
        ValidationErrors (empty = valid). Does not touch the database or
        filesystem — purely checks the provided data.
        """
        errors: list[ValidationError] = []

        if not data.name.strip():
            errors.append(ValidationError("name", "Name is required."))

        if not data.image_path or not Path(data.image_path).exists():
            errors.append(ValidationError("image", "Please select a valid image file."))
        elif data.image_path:
            try:
                with Image.open(data.image_path) as img:
                    img.verify()
            except (UnidentifiedImageError, Exception):
                errors.append(ValidationError("image", "The selected file is not a readable image."))

        if data.price_text.strip():
            try:
                price = float(data.price_text.strip())
                if price < 0:
                    errors.append(ValidationError("price", "Price cannot be negative."))
            except ValueError:
                errors.append(ValidationError("price", "Price must be a number (e.g. 29.99)."))

        return errors

    def _parse_price(self, price_text: str) -> float | None:
        text = price_text.strip()
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return None

    def create_clothing_item_sync(self, data: AddClothingData) -> int:
        """
        Run the full pipeline and persist the new clothing item.
        Returns the new item's database id on success.

        Failure recovery: if background removal fails, the item is still
        saved with background_removal_status=FAILED and the original image
        used as the display image — original is never lost, retry is
        possible later. This is the only place this decision is made.

        Raises ValueError for validation failures. Raises RuntimeError for
        unrecoverable pipeline failures (e.g. original could not be saved).
        """
        errors = self.validate(data)
        if errors:
            raise ValueError(errors[0].message)

        result: PipelineResult = self._pipeline_service.run_pipeline(data.image_path)

        if not result.original_path.exists():
            raise RuntimeError(
                "Failed to save the original image. Please check disk space and permissions."
            )

        if result.status == BackgroundRemovalStatus.SUCCESS:
            processed_path = str(result.processed_path)
            thumbnail_path = str(result.thumbnail_path)
            status = BackgroundRemovalStatus.SUCCESS
        else:
            # Background removal failed — save item anyway with original
            # as fallback display image. background_removal_status=FAILED
            # flags it for retry later.
            processed_path = str(result.original_path)
            thumbnail_path = str(result.original_path)
            status = BackgroundRemovalStatus.FAILED

        item = ClothingItem(
            id=None,
            category_id=data.category_id,
            name=data.name.strip(),
            brand=data.brand.strip() or None,
            color=data.color.strip() or None,
            price=self._parse_price(data.price_text),
            size=data.size.strip() or None,
            purchase_date=data.purchase_date.strip() or None,
            notes=data.notes.strip() or None,
            original_image_path=str(result.original_path),
            processed_image_path=processed_path,
            thumbnail_path=thumbnail_path,
            background_removal_status=status,
        )

        return self._repository.create(item)

    # ------------------------------------------------------------------
    # Edit (Milestone 10)
    # ------------------------------------------------------------------

    def validate_edit(self, data: EditClothingData) -> list[ValidationError]:
        """
        Validate EditClothingData. Image is optional in edit mode — if
        new_image_path is provided, it must exist and be a readable image.
        Name is still required.
        """
        errors: list[ValidationError] = []

        if not data.name.strip():
            errors.append(ValidationError("name", "Name is required."))

        if data.new_image_path is not None:
            if not Path(data.new_image_path).exists():
                errors.append(ValidationError("image", "The selected image file does not exist."))
            else:
                try:
                    with Image.open(data.new_image_path) as img:
                        img.verify()
                except (UnidentifiedImageError, Exception):
                    errors.append(ValidationError("image", "The selected file is not a readable image."))

        if data.price_text.strip():
            try:
                price = float(data.price_text.strip())
                if price < 0:
                    errors.append(ValidationError("price", "Price cannot be negative."))
            except ValueError:
                errors.append(ValidationError("price", "Price must be a number (e.g. 29.99)."))

        return errors

    def update_clothing_item_sync(self, data: EditClothingData) -> None:
        """
        Update an existing clothing item. If new_image_path is provided,
        re-runs the full image pipeline (same failure-recovery behaviour as
        create: saves with original as fallback if background removal
        fails). If new_image_path is None, the existing image paths are
        preserved untouched — no pipeline re-run, no extra API calls.

        Raises ValueError on validation failure, RuntimeError on
        unrecoverable pipeline failure.
        """
        errors = self.validate_edit(data)
        if errors:
            raise ValueError(errors[0].message)

        existing = self._repository.get_by_id(data.item_id)
        if existing is None:
            raise RuntimeError(f"Clothing item {data.item_id} no longer exists.")

        if data.new_image_path is not None:
            # User chose a new image — re-run the pipeline.
            result: PipelineResult = self._pipeline_service.run_pipeline(data.new_image_path)

            if not result.original_path.exists():
                raise RuntimeError(
                    "Failed to save the new image. Please check disk space and permissions."
                )

            if result.status == BackgroundRemovalStatus.SUCCESS:
                original_path = str(result.original_path)
                processed_path = str(result.processed_path)
                thumbnail_path = str(result.thumbnail_path)
                bg_status = BackgroundRemovalStatus.SUCCESS
            else:
                original_path = str(result.original_path)
                processed_path = str(result.original_path)
                thumbnail_path = str(result.original_path)
                bg_status = BackgroundRemovalStatus.FAILED
        else:
            # No new image — keep everything from the existing item.
            original_path = existing.original_image_path
            processed_path = existing.processed_image_path
            thumbnail_path = existing.thumbnail_path
            bg_status = existing.background_removal_status

        updated_item = ClothingItem(
            id=data.item_id,
            category_id=existing.category_id,  # category never changes on edit
            name=data.name.strip(),
            brand=data.brand.strip() or None,
            color=data.color.strip() or None,
            price=self._parse_price(data.price_text),
            size=data.size.strip() or None,
            purchase_date=data.purchase_date.strip() or None,
            notes=data.notes.strip() or None,
            original_image_path=original_path,
            processed_image_path=processed_path,
            thumbnail_path=thumbnail_path,
            background_removal_status=bg_status,
            is_favorite=existing.is_favorite,
            wear_count=existing.wear_count,
            is_in_laundry=existing.is_in_laundry,
        )

        self._repository.update(updated_item)
