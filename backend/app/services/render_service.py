from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.config import PREVIEWS_DIR


def _hex_to_bgr(hex_color: str) -> Tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        return (180, 190, 200)
    try:
        r = int(cleaned[0:2], 16)
        g = int(cleaned[2:4], 16)
        b = int(cleaned[4:6], 16)
        return (b, g, r)
    except ValueError:
        return (180, 190, 200)


def _generate_procedural_texture(
    height: int, width: int, bgr: Tuple[int, int, int], texture: str
) -> np.ndarray:
    base = np.full((height, width, 3), bgr, dtype=np.float32)
    tex = (texture or "smooth").lower()

    if tex == "textured":
        rng = np.random.default_rng(42)
        noise = rng.normal(0, 14, (height, width, 1)).astype(np.float32)
        base = np.clip(base + noise, 0, 255)
    elif tex == "tile":
        step_y = max(24, height // 14)
        step_x = max(32, width // 14)
        base[::step_y, :, :] *= 0.78
        base[1::step_y, :, :] *= 0.85
        base[:, ::step_x, :] *= 0.78
        base[:, 1::step_x, :] *= 0.85
    elif tex == "stone":
        rng = np.random.default_rng(7)
        noise = rng.normal(0, 12, (height, width, 1)).astype(np.float32)
        base = np.clip(base + noise, 0, 255)
        row_h = max(20, height // 18)
        col_w = max(40, width // 10)
        base[::row_h, :, :] *= 0.72
        for row in range(0, height, row_h):
            offset = col_w // 2 if (row // row_h) % 2 else 0
            base[row : row + row_h, offset::col_w, :] *= 0.72
    elif tex == "wood":
        y_idx = np.arange(height, dtype=np.float32)[:, None]
        grain = (np.sin(y_idx * 0.35) * 12.0)[..., None]
        base = np.clip(base + grain, 0, 255)
        plank_w = max(45, width // 10)
        base[:, ::plank_w, :] *= 0.80
    elif tex == "metal":
        x_idx = np.arange(width, dtype=np.float32)[None, :]
        sheen = (np.sin(x_idx * 0.08) * 14.0)[..., None]
        base = np.clip(base + sheen, 0, 255)
    elif tex == "glass":
        base = np.clip(base * 1.15 + 20, 0, 255)

    return base.astype(np.uint8)


def render_project_preview(
    project_id: str,
    image_path: str,
    regions: List[Dict],
    region_materials: List[Dict],
    design_id: str = "default",
) -> Path:
    """
    Apply material color/texture overlays strictly inside each region's mask.
    Pixels outside the union of masks are preserved 100% unchanged.
    """
    orig = cv2.imread(image_path, cv2.IMREAD_COLOR)
    if orig is None:
        raise FileNotFoundError(f"Original image not found at {image_path}")

    h, w = orig.shape[:2]
    result = orig.copy()

    # Map region_id -> material choice
    mat_map = {item["region_id"]: item for item in region_materials}

    # Convert original to grayscale luminance to preserve lighting/shadows
    gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    luminance = np.clip(gray * 0.75 + 0.35, 0.25, 1.25)[..., None]

    for reg in regions:
        if not reg.get("visible", True):
            continue
        reg_id = reg["region_id"]
        choice = mat_map.get(reg_id)
        if not choice:
            continue

        mask_path_str: Optional[str] = reg.get("mask_path")
        if not mask_path_str or not Path(mask_path_str).exists():
            continue

        mask = cv2.imread(mask_path_str, cv2.IMREAD_GRAYSCALE)
        if mask is None or mask.shape[:2] != (h, w):
            continue

        bgr = _hex_to_bgr(choice.get("color") or "#D8C7A6")
        texture = choice.get("texture") or "smooth"
        tex_img = _generate_procedural_texture(h, w, bgr, texture).astype(np.float32)

        # Blend texture with original lighting and feather mask edges slightly
        lit_tex = np.clip(tex_img * luminance, 0, 255)
        alpha = 0.55 if texture == "glass" else 0.72
        feathered = cv2.GaussianBlur(mask, (5, 5), 0).astype(np.float32) / 255.0
        # Keep pixels strictly outside the binary mask 100% unchanged
        feathered[mask == 0] = 0.0
        blend_w = (feathered * alpha)[..., None]
        blended = np.clip(
            result.astype(np.float32) * (1.0 - blend_w) + lit_tex * blend_w, 0, 255
        ).astype(np.uint8)

        mask_bool = mask > 0
        result[mask_bool] = blended[mask_bool]

    safe_proj = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
    safe_des = "".join(c for c in design_id if c.isalnum() or c in ("-", "_"))
    out_path = PREVIEWS_DIR / f"{safe_proj}-{safe_des}-preview.png"
    cv2.imwrite(str(out_path), result)
    return out_path
