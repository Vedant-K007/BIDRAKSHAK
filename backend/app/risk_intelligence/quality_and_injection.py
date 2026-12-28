"""OpenCV-based Document Quality Assessment and Prompt-Injection Screening."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import cv2  # type: ignore[import-not-found]
    import numpy as np  # type: ignore[import-not-found]

    _HAS_CV2 = True
except ImportError:
    cv2 = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]
    _HAS_CV2 = False

from PIL import Image, ImageFilter, ImageStat
from pydantic import BaseModel, Field

from reliability.decision_engine import detect_prompt_injection


class QualityThresholds(BaseModel):
    """Configurable deterministic thresholds for OpenCV page quality checks."""

    min_laplacian_var: float = 50.0
    max_skew_degrees: float = 3.0
    min_width_px: int = 800
    min_height_px: int = 1000
    min_contrast_std: float = 18.0
    edge_crop_ink_ratio: float = 0.25


class PageQualityReport(BaseModel):
    """Quality and security screening result for a single rendered page."""

    document_name: str
    page_number: int = Field(ge=1)
    image_path: str
    width_px: int
    height_px: int
    laplacian_variance: float
    skew_degrees: float
    contrast_std: float
    is_readable: bool
    quality_warnings: list[str] = Field(default_factory=list)
    injection_warnings: list[str] = Field(default_factory=list)


def _estimate_skew_degrees(gray: Any) -> float:
    """Estimate dominant text-block skew angle using OpenCV minAreaRect."""
    if not _HAS_CV2 or cv2 is None or np is None:
        return 0.0
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 50:
        return 0.0
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    # Normalize near-90 degree rectangle swaps
    if abs(angle) > 45:
        angle = 90 - abs(angle)
    return round(float(abs(angle)), 2)


class DocumentQualityAnalyzer:
    """Detects blur, skew, low resolution, poor contrast, cropping, and prompt injection."""

    def __init__(self, thresholds: QualityThresholds | None = None) -> None:
        self.thresholds = thresholds or QualityThresholds()

    def analyze_page(
        self,
        image_path: Path,
        *,
        document_name: str,
        page_number: int,
        extracted_text: str | None = None,
    ) -> PageQualityReport:
        if not _HAS_CV2 or cv2 is None or np is None:
            try:
                with Image.open(image_path) as pil_img:
                    gray_pil = pil_img.convert("L")
                    w, h = gray_pil.size
                    contrast_std = round(float(ImageStat.Stat(gray_pil).stddev[0]), 2)
                    edges = gray_pil.filter(ImageFilter.FIND_EDGES)
                    lap_var = round(float(ImageStat.Stat(edges).var[0]), 2)
            except Exception:
                return PageQualityReport(
                    document_name=document_name,
                    page_number=page_number,
                    image_path=str(image_path),
                    width_px=0,
                    height_px=0,
                    laplacian_variance=0.0,
                    skew_degrees=0.0,
                    contrast_std=0.0,
                    is_readable=False,
                    quality_warnings=["MISSING_OR_UNREADABLE_IMAGE"],
                    injection_warnings=detect_prompt_injection(extracted_text),
                )

            warnings_pil: list[str] = []
            if w < self.thresholds.min_width_px or h < self.thresholds.min_height_px:
                warnings_pil.append("LOW_RESOLUTION")
            if lap_var < self.thresholds.min_laplacian_var:
                warnings_pil.append("BLURRED_PAGE")
            if contrast_std < self.thresholds.min_contrast_std:
                warnings_pil.append("POOR_CONTRAST")
            inj_warnings_pil = detect_prompt_injection(extracted_text)
            is_readable_pil = "BLURRED_PAGE" not in warnings_pil
            return PageQualityReport(
                document_name=document_name,
                page_number=page_number,
                image_path=str(image_path),
                width_px=w,
                height_px=h,
                laplacian_variance=lap_var,
                skew_degrees=0.0,
                contrast_std=contrast_std,
                is_readable=is_readable_pil,
                quality_warnings=warnings_pil,
                injection_warnings=inj_warnings_pil,
            )

        img = cv2.imread(str(image_path))
        if img is None:
            return PageQualityReport(
                document_name=document_name,
                page_number=page_number,
                image_path=str(image_path),
                width_px=0,
                height_px=0,
                laplacian_variance=0.0,
                skew_degrees=0.0,
                contrast_std=0.0,
                is_readable=False,
                quality_warnings=["MISSING_OR_UNREADABLE_IMAGE"],
                injection_warnings=detect_prompt_injection(extracted_text),
            )

        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        lap_var = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)
        contrast_std = round(float(np.std(gray)), 2)
        skew = _estimate_skew_degrees(gray)

        warnings: list[str] = []
        if w < self.thresholds.min_width_px or h < self.thresholds.min_height_px:
            warnings.append("LOW_RESOLUTION")
        if lap_var < self.thresholds.min_laplacian_var:
            warnings.append("BLURRED_PAGE")
        if contrast_std < self.thresholds.min_contrast_std:
            warnings.append("POOR_CONTRAST")
        if skew > self.thresholds.max_skew_degrees:
            warnings.append("SKEWED_PAGE")

        # Edge-crop check: high dark-pixel ratio on 2px outer border indicates clipped/cropped text
        _, bin_inv = cv2.threshold(gray, 200, 1, cv2.THRESH_BINARY_INV)
        border = np.concatenate(
            [bin_inv[:2, :].ravel(), bin_inv[-2:, :].ravel(), bin_inv[:, :2].ravel(), bin_inv[:, -2:].ravel()]
        )
        if float(np.mean(border)) > self.thresholds.edge_crop_ink_ratio:
            warnings.append("CROPPED_BORDER")

        inj_warnings = detect_prompt_injection(extracted_text)
        is_readable = "MISSING_OR_UNREADABLE_IMAGE" not in warnings and "BLURRED_PAGE" not in warnings

        return PageQualityReport(
            document_name=document_name,
            page_number=page_number,
            image_path=str(image_path),
            width_px=w,
            height_px=h,
            laplacian_variance=lap_var,
            skew_degrees=skew,
            contrast_std=contrast_std,
            is_readable=is_readable,
            quality_warnings=warnings,
            injection_warnings=inj_warnings,
        )

