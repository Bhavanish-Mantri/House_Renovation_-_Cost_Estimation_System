from pathlib import Path
from typing import List

import cv2
import numpy as np

from app.config import MASKS_DIR


def create_region_mask(
    project_id: str,
    region_id: str,
    polygon: List[List[float]],
    width: int,
    height: int,
) -> Path:
    """Create a binary mask PNG at original image dimensions (width x height)."""
    mask = np.zeros((height, width), dtype=np.uint8)
    pts = np.array([[int(round(x)), int(round(y))] for x, y in polygon], dtype=np.int32)
    pts[:, 0] = np.clip(pts[:, 0], 0, width - 1)
    pts[:, 1] = np.clip(pts[:, 1], 0, height - 1)
    cv2.fillPoly(mask, [pts], 255)

    safe_proj = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
    safe_reg = "".join(c for c in region_id if c.isalnum() or c in ("-", "_"))
    out_path = MASKS_DIR / f"{safe_proj}_{safe_reg}.png"
    cv2.imwrite(str(out_path), mask)
    return out_path
