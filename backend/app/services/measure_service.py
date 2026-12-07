import math
from typing import Dict, List, Tuple

import cv2
import numpy as np


def feet_per_pixel(pixel_length: float, real_length_ft: float) -> float:
    """Compute feet-per-pixel from a reference line. Both inputs must be > 0."""
    if pixel_length <= 0:
        raise ValueError("pixel_length must be greater than 0.")
    if real_length_ft <= 0:
        raise ValueError("real_length_ft must be greater than 0.")
    return float(real_length_ft) / float(pixel_length)


def polygon_area_px(polygon: List[List[float]]) -> float:
    """Compute polygon area in square pixels using the shoelace formula."""
    if len(polygon) < 3:
        return 0.0
    area = 0.0
    n = len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def region_dimensions(polygon: List[List[float]], fpp: float) -> Dict[str, float]:
    """Return bounding-box width_ft, height_ft, and polygon area_sqft."""
    if fpp <= 0:
        raise ValueError("feet_per_pixel must be greater than 0.")
    if len(polygon) < 3:
        return {"width_ft": 0.0, "height_ft": 0.0, "area_sqft": 0.0}
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    width_ft = (max(xs) - min(xs)) * fpp
    height_ft = (max(ys) - min(ys)) * fpp
    area_sqft = polygon_area_px(polygon) * (fpp ** 2)
    return {
        "width_ft": round(width_ft, 2),
        "height_ft": round(height_ft, 2),
        "area_sqft": round(area_sqft, 2),
    }


def compute_calibration_from_points(
    p1: Tuple[float, float], p2: Tuple[float, float], real_length_ft: float
) -> float:
    px_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    return feet_per_pixel(px_len, real_length_ft)


def compute_opening_overlap_sqft(
    wall_polygon: List[List[float]],
    opening_polygons: List[List[List[float]]],
    fpp: float,
) -> float:
    """Compute total overlap area (sq.ft.) of opening polygons inside a wall polygon."""
    if fpp <= 0 or len(wall_polygon) < 3 or not opening_polygons:
        return 0.0

    all_pts = list(wall_polygon)
    for op in opening_polygons:
        all_pts.extend(op)
    max_x = max(int(math.ceil(p[0])) for p in all_pts) + 2
    max_y = max(int(math.ceil(p[1])) for p in all_pts) + 2
    w = max(1, min(max_x, 4000))
    h = max(1, min(max_y, 4000))

    wall_mask = np.zeros((h, w), dtype=np.uint8)
    w_pts = np.array([[int(round(p[0])), int(round(p[1]))] for p in wall_polygon], dtype=np.int32)
    cv2.fillPoly(wall_mask, [w_pts], 1)

    op_mask = np.zeros((h, w), dtype=np.uint8)
    for op in opening_polygons:
        if len(op) < 3:
            continue
        o_pts = np.array([[int(round(p[0])), int(round(p[1]))] for p in op], dtype=np.int32)
        cv2.fillPoly(op_mask, [o_pts], 1)

    overlap_px = int(np.sum((wall_mask > 0) & (op_mask > 0)))
    return round(overlap_px * (fpp ** 2), 2)
