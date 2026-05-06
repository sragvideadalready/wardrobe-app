"""
Enums for ClothingItem fields whose valid values are constrained at the
database level.

BackgroundRemovalStatus mirrors the CHECK constraint on
clothing_items.background_removal_status in database/schema.sql exactly:
('pending', 'success', 'failed'). Keeping this as a Python enum (rather
than passing raw strings around) lets ImagePipelineService (Milestone 8)
and any UI consuming this field rely on a fixed, typo-proof set of values.
"""

from __future__ import annotations

from enum import Enum


class BackgroundRemovalStatus(str, Enum):
    """
    Subclasses str so values serialize directly to/from the database
    column without extra conversion (e.g. BackgroundRemovalStatus.PENDING
    == "pending" is True, and str(status) round-trips cleanly).
    """

    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
