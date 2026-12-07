from typing import Any, Dict, List
import cv2
import numpy as np


def check_image_quality(image_path: str) -> Dict[str, Any]:
    """
    Check Laplacian variance (blur) and mean brightness.
    Returns dict with 'ok', 'error', and 'warnings'.
    """
    img = cv2.imread(image_path, cv2.IMREAD_COLOR)
    if img is None:
        return {"ok": False, "error": "Could not decode image for quality check.", "warnings": []}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())

    guidance = "Please retake a straight-on, full-facade photo in good daylight with no heavy obstruction."
    warnings: List[str] = []

    if lap_var < 25.0:
        return {
            "ok": False,
            "error": f"Image is too blurry (sharpness score {lap_var:.1f}). {guidance}",
            "warnings": [],
        }
    if brightness < 25.0:
        return {
            "ok": False,
            "error": f"Image is too dark (brightness {brightness:.1f}/255). {guidance}",
            "warnings": [],
        }
    if brightness > 240.0:
        return {
            "ok": False,
            "error": f"Image is overexposed (brightness {brightness:.1f}/255). {guidance}",
            "warnings": [],
        }

    if lap_var < 60.0:
        warnings.append(f"Image appears slightly soft (sharpness {lap_var:.1f}). {guidance}")
    if brightness < 55.0 or brightness > 215.0:
        warnings.append(f"Lighting is suboptimal (brightness {brightness:.1f}/255). {guidance}")

    return {"ok": True, "error": None, "warnings": warnings}


def _clamp_poly(poly: List[List[float]], w: int, h: int) -> List[List[float]]:
    return [
        [round(max(0.0, min(float(w - 1), pt[0])), 1), round(max(0.0, min(float(h - 1), pt[1])), 1)]
        for pt in poly
    ]


def suggest_facade_regions(image_path: str) -> List[Dict[str, Any]]:
    """
    Use OpenCV + NumPy to propose candidate polygons:
    - Main facade (GrabCut + morphological cleanup)
    - Openings: windows & doors (adaptive threshold + contour rectangularity)
    - Pillars/columns (vertical edge detection)
    - Parapet / railing (HoughLinesP horizontal bands)
    """
    img = cv2.imread(image_path, cv2.IMREAD_COLOR)
    if img is None:
        return []

    h, w = img.shape[:2]
    scale = min(1.0, 800.0 / max(h, w))
    small = cv2.resize(img, (max(1, int(w * scale)), max(1, int(h * scale)))) if scale < 1.0 else img.copy()
    sh, sw = small.shape[:2]

    suggestions: List[Dict[str, Any]] = []
    facade_bbox = (int(sw * 0.1), int(sh * 0.1), int(sw * 0.8), int(sh * 0.8))

    # 1. Main facade via GrabCut + morphological cleanup
    try:
        mask = np.zeros((sh, sw), np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)
        rect = (int(sw * 0.06), int(sh * 0.06), int(sw * 0.88), int(sh * 0.88))
        cv2.grabCut(small, mask, rect, bgd_model, fgd_model, 3, cv2.GC_INIT_WITH_RECT)
        fg_mask = np.where((mask == 2) | (mask == 0), 0, 255).astype("uint8")

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)

        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(fg_mask)
        if num_labels > 1:
            largest_label = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            clean_mask = np.where(labels == largest_label, 255, 0).astype("uint8")
            contours, _ = cv2.findContours(clean_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                largest = max(contours, key=cv2.contourArea)
                area = cv2.contourArea(largest)
                if area >= (sh * sw * 0.05):
                    eps = 0.02 * cv2.arcLength(largest, True)
                    approx = cv2.approxPolyDP(largest, eps, True)
                    poly = _clamp_poly([[pt[0][0] / scale, pt[0][1] / scale] for pt in approx], w, h)
                    if len(poly) >= 3:
                        facade_bbox = cv2.boundingRect(largest)
                        suggestions.append(
                            {
                                "region_id": "suggested-wall-1",
                                "name": "Suggested Main Facade",
                                "category": "wall",
                                "polygon": poly,
                                "material_id": None,
                                "color": None,
                                "texture": None,
                                "visible": True,
                                "suggested": True,
                                "confidence": "medium",
                            }
                        )
    except Exception:
        pass

    if not suggestions:
        suggestions.append(
            {
                "region_id": "suggested-wall-1",
                "name": "Suggested Main Facade (Fallback)",
                "category": "wall",
                "polygon": _clamp_poly(
                    [[w * 0.12, h * 0.15], [w * 0.88, h * 0.15], [w * 0.88, h * 0.85], [w * 0.12, h * 0.85]],
                    w,
                    h,
                ),
                "material_id": None,
                "color": None,
                "texture": None,
                "visible": True,
                "suggested": True,
                "confidence": "low",
            }
        )
        return suggestions

    fx, fy, fw, fh = facade_bbox
    facade_area = max(1, fw * fh)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    roi_gray = gray[fy : fy + fh, fx : fx + fw]

    # 2. Openings (windows / doors) inside facade bounding box
    try:
        blurred = cv2.GaussianBlur(roi_gray, (5, 5), 0)
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 6
        )
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        win_idx = 1
        door_idx = 1
        for cnt in sorted(contours, key=cv2.contourArea, reverse=True):
            if len(suggestions) >= 12:
                break
            c_area = cv2.contourArea(cnt)
            if c_area < facade_area * 0.003 or c_area > facade_area * 0.15:
                continue
            bx, by, bw, bh = cv2.boundingRect(cnt)
            if bw < 6 or bh < 6:
                continue
            aspect = bh / float(bw)
            if aspect < 0.3 or aspect > 3.5:
                continue
            rect_area = cv2.minAreaRect(cnt)[1]
            min_rect_area = max(1.0, rect_area[0] * rect_area[1])
            rectangularity = c_area / min_rect_area
            if rectangularity < 0.7:
                continue

            is_door = aspect > 1.8 and (by + bh) >= (fh * 0.80)
            cat = "door" if is_door else "window"
            rid = f"suggested-{cat}-{door_idx if is_door else win_idx}"
            rname = f"Suggested Door {door_idx}" if is_door else f"Suggested Window {win_idx}"
            if is_door:
                door_idx += 1
            else:
                win_idx += 1

            gx, gy = fx + bx, fy + by
            poly = _clamp_poly(
                [
                    [gx / scale, gy / scale],
                    [(gx + bw) / scale, gy / scale],
                    [(gx + bw) / scale, (gy + bh) / scale],
                    [gx / scale, (gy + bh) / scale],
                ],
                w,
                h,
            )
            suggestions.append(
                {
                    "region_id": rid,
                    "name": rname,
                    "category": cat,
                    "polygon": poly,
                    "material_id": None,
                    "color": None,
                    "texture": None,
                    "visible": True,
                    "suggested": True,
                    "confidence": "medium" if rectangularity > 0.82 else "low",
                }
            )
    except Exception:
        pass

    # 3. Pillars / columns (tall narrow vertical rectangles, h/w > 4)
    try:
        sobel_x = cv2.Sobel(roi_gray, cv2.CV_64F, 1, 0, ksize=3)
        abs_sx = np.uint8(np.clip(np.abs(sobel_x), 0, 255))
        _, v_bin = cv2.threshold(abs_sx, 50, 255, cv2.THRESH_BINARY)
        v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 15))
        v_closed = cv2.morphologyEx(v_bin, cv2.MORPH_CLOSE, v_kernel)
        v_contours, _ = cv2.findContours(v_closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        pil_idx = 1
        for cnt in sorted(v_contours, key=cv2.contourArea, reverse=True):
            if len(suggestions) >= 12:
                break
            bx, by, bw, bh = cv2.boundingRect(cnt)
            if bw < 4 or bh < fh * 0.25:
                continue
            if (bh / float(bw)) > 4.0:
                gx, gy = fx + bx, fy + by
                poly = _clamp_poly(
                    [
                        [gx / scale, gy / scale],
                        [(gx + bw) / scale, gy / scale],
                        [(gx + bw) / scale, (gy + bh) / scale],
                        [gx / scale, (gy + bh) / scale],
                    ],
                    w,
                    h,
                )
                suggestions.append(
                    {
                        "region_id": f"suggested-pillar-{pil_idx}",
                        "name": f"Suggested Pillar {pil_idx}",
                        "category": "pillar",
                        "polygon": poly,
                        "material_id": None,
                        "color": None,
                        "texture": None,
                        "visible": True,
                        "suggested": True,
                        "confidence": "low",
                    }
                )
                pil_idx += 1
    except Exception:
        pass

    # 4. Parapet / railing via HoughLinesP
    try:
        edges = cv2.Canny(roi_gray, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=60, minLineLength=int(fw * 0.35), maxLineGap=15)
        if lines is not None and len(suggestions) < 12:
            for line in lines[:3]:
                x1, y1, x2, y2 = line[0]
                if abs(y2 - y1) <= 8 and abs(x2 - x1) >= fw * 0.35:
                    ymid = (y1 + y2) / 2.0
                    is_parapet = ymid < fh * 0.25
                    cat = "parapet" if is_parapet else "railing"
                    gy1 = fy + max(0, ymid - 8)
                    gy2 = fy + min(fh, ymid + 8)
                    gx1 = fx + min(x1, x2)
                    gx2 = fx + max(x1, x2)
                    poly = _clamp_poly(
                        [
                            [gx1 / scale, gy1 / scale],
                            [gx2 / scale, gy1 / scale],
                            [gx2 / scale, gy2 / scale],
                            [gx1 / scale, gy2 / scale],
                        ],
                        w,
                        h,
                    )
                    suggestions.append(
                        {
                            "region_id": f"suggested-{cat}-1",
                            "name": f"Suggested {cat.capitalize()}",
                            "category": cat,
                            "polygon": poly,
                            "material_id": None,
                            "color": None,
                            "texture": None,
                            "visible": True,
                            "suggested": True,
                            "confidence": "low",
                        }
                    )
                    break
    except Exception:
        pass

    return suggestions[:12]
