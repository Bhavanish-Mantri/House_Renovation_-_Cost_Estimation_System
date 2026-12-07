import io
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel

from app.config import (
    ALLOWED_IMAGE_TYPES,
    MAX_UPLOAD_SIZE_BYTES,
    MAX_UPLOAD_SIZE_MB,
    MIN_IMAGE_HEIGHT,
    MIN_IMAGE_WIDTH,
    UPLOADS_DIR,
)
from app.routes.materials import load_materials
from app.schemas.project import ProjectCreateResponse, ProjectDetail, RegionItem
from app.services.estimation_service import EstimateRequest, calculate_project_estimate
from app.services.mask_service import create_region_mask
from app.services.measure_service import (
    compute_calibration_from_points,
    compute_opening_overlap_sqft,
    region_dimensions,
)
from app.services.render_service import render_project_preview
from app.services.report_service import generate_project_pdf
from app.services.storage_service import list_projects, load_project, save_project
from app.services.suggest_service import check_image_quality, suggest_facade_regions

router = APIRouter(prefix="/api/projects", tags=["projects"])

EXT_MAP = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


@router.post("", response_model=ProjectCreateResponse)
async def create_project(
    image: UploadFile = File(...),
    project_name: Optional[str] = Form(default=None),
):
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{image.content_type}'. Allowed: JPG, PNG, WebP.",
        )

    raw_bytes = await image.read()
    if len(raw_bytes) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {MAX_UPLOAD_SIZE_MB} MB.",
        )

    try:
        pil_img = Image.open(io.BytesIO(raw_bytes))
        pil_img = ImageOps.exif_transpose(pil_img)
        pil_img.load()
    except (UnidentifiedImageError, Exception) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid or corrupted image file: {exc}")

    width, height = pil_img.size
    if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
        raise HTTPException(
            status_code=400,
            detail=f"Image dimensions ({width}x{height}) are too small. Minimum is {MIN_IMAGE_WIDTH}x{MIN_IMAGE_HEIGHT}.",
        )

    project_id = f"proj-{uuid.uuid4().hex[:10]}"
    ext = EXT_MAP.get(image.content_type, ".jpg")
    filename = f"{project_id}{ext}"
    dest_path = UPLOADS_DIR / filename

    if ext == ".jpg" and pil_img.mode in ("RGBA", "P"):
        pil_img = pil_img.convert("RGB")
    pil_img.save(dest_path)

    quality = check_image_quality(str(dest_path))
    if not quality["ok"]:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=quality["error"])

    clean_name = (project_name or "").strip() or (image.filename or "Untitled House Project")
    image_url = f"/storage/uploads/{filename}"

    project_data = {
        "project_id": project_id,
        "project_name": clean_name,
        "image_url": image_url,
        "image_path": str(dest_path),
        "image_width": width,
        "image_height": height,
        "preview_url": None,
        "designs": [],
        "regions": [],
        "rate_overrides": {},
        "quality_warnings": quality["warnings"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    save_project(project_data)

    return ProjectCreateResponse(
        project_id=project_id,
        project_name=clean_name,
        image_url=image_url,
        image_width=width,
        image_height=height,
        quality_warnings=quality["warnings"],
    )


@router.get("")
def get_projects():
    projects = list_projects()
    return [
        {
            "project_id": p["project_id"],
            "project_name": p["project_name"],
            "image_url": p["image_url"],
            "image_width": p["image_width"],
            "image_height": p["image_height"],
            "created_at": p.get("created_at", ""),
        }
        for p in projects
    ]


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: str):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return ProjectDetail(**project)


class RegionsSaveRequest(BaseModel):
    regions: List[RegionItem]


@router.post("/{project_id}/regions")
def save_project_regions(project_id: str, payload: RegionsSaveRequest):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    width = project["image_width"]
    height = project["image_height"]

    saved_regions = []
    for reg in payload.regions:
        reg_dict = reg.model_dump()
        mask_path = create_region_mask(
            project_id=project_id,
            region_id=reg.region_id,
            polygon=reg.polygon,
            width=width,
            height=height,
        )
        reg_dict["mask_path"] = str(mask_path)
        saved_regions.append(reg_dict)

    project["regions"] = saved_regions
    save_project(project)

    return {"project_id": project_id, "regions_saved": len(saved_regions)}


@router.post("/{project_id}/suggest-regions")
def suggest_regions(project_id: str):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    suggestions = suggest_facade_regions(project["image_path"])
    return {
        "project_id": project_id,
        "note": "Suggested regions are approximate OpenCV proposals. Please review, edit, or redraw as needed.",
        "regions": suggestions,
    }


class MeasureRequest(BaseModel):
    point1: List[float]
    point2: List[float]
    real_length_ft: float = 7.0


@router.post("/{project_id}/measure")
def measure_project_regions(project_id: str, payload: MeasureRequest):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    if len(payload.point1) != 2 or len(payload.point2) != 2:
        raise HTTPException(status_code=400, detail="point1 and point2 must each have [x, y] coordinates.")

    try:
        fpp = compute_calibration_from_points(
            (payload.point1[0], payload.point1[1]),
            (payload.point2[0], payload.point2[1]),
            payload.real_length_ft,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    measured = []
    for reg in project.get("regions", []):
        dims = region_dimensions(reg.get("polygon", []), fpp)
        measured.append(
            {
                "region_id": reg["region_id"],
                "width_ft": dims["width_ft"],
                "height_ft": dims["height_ft"],
                "area_sqft": dims["area_sqft"],
                "source": "calibrated-estimate",
            }
        )

    project["calibration"] = {
        "feet_per_pixel": fpp,
        "real_length_ft": payload.real_length_ft,
        "point1": payload.point1,
        "point2": payload.point2,
    }
    save_project(project)

    return {
        "project_id": project_id,
        "feet_per_pixel": fpp,
        "real_length_ft": payload.real_length_ft,
        "warning": "Perspective distortion makes single-photo calibration approximate (+/-15-25% for a frontal photo).",
        "regions": measured,
    }


@router.post("/{project_id}/deduct-openings")
def deduct_openings(project_id: str):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    calib = project.get("calibration")
    if not calib or not calib.get("feet_per_pixel"):
        raise HTTPException(status_code=400, detail="Calibrate scale first before deducting detected openings.")

    fpp = float(calib["feet_per_pixel"])
    regions = project.get("regions", [])
    opening_polys = [
        r["polygon"] for r in regions if r.get("category") in ("window", "door") and len(r.get("polygon", [])) >= 3
    ]

    deductions = {}
    for r in regions:
        if r.get("category") not in ("window", "door"):
            deductions[r["region_id"]] = compute_opening_overlap_sqft(r.get("polygon", []), opening_polys, fpp)

    return {"project_id": project_id, "deductions": deductions}


class RegionMaterialChoice(BaseModel):
    region_id: str
    material_id: str
    color: Optional[str] = "#D8C7A6"
    texture: Optional[str] = "smooth"


class PreviewRequest(BaseModel):
    region_materials: List[RegionMaterialChoice]
    design_id: Optional[str] = "option-a"
    design_name: Optional[str] = "Option A"


@router.post("/{project_id}/preview")
def generate_preview(project_id: str, payload: PreviewRequest):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    design_id = (payload.design_id or "option-a").strip()
    design_name = (payload.design_name or design_id).strip()

    out_path = render_project_preview(
        project_id=project_id,
        image_path=project["image_path"],
        regions=project.get("regions", []),
        region_materials=[rm.model_dump() for rm in payload.region_materials],
        design_id=design_id,
    )
    preview_url = f"/storage/previews/{out_path.name}"
    project["preview_url"] = preview_url
    project["preview_path"] = str(out_path)

    designs = [d for d in project.get("designs", []) if d.get("design_id") != design_id]
    designs.append(
        {
            "design_id": design_id,
            "name": design_name,
            "region_materials": [rm.model_dump() for rm in payload.region_materials],
            "preview_url": preview_url,
            "preview_path": str(out_path),
        }
    )
    project["designs"] = designs
    save_project(project)
    return {"preview_url": preview_url, "design_id": design_id, "designs": designs}


@router.post("/{project_id}/estimate")
def estimate_project(project_id: str, payload: EstimateRequest):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    region_names = {r["region_id"]: r["name"] for r in project.get("regions", [])}
    try:
        result = calculate_project_estimate(
            request=payload,
            materials_catalog=load_materials(),
            region_names_map=region_names,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    project["last_estimate"] = result
    project["rate_overrides"] = {k: v.model_dump(exclude_none=True) for k, v in payload.overrides.items()}
    save_project(project)
    return result


class ReportRequest(BaseModel):
    design_id: Optional[str] = None


@router.post("/{project_id}/report")
def create_report(project_id: str, payload: Optional[ReportRequest] = None):
    project = load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    design_id = payload.design_id if payload else None
    out_path = generate_project_pdf(
        project=project,
        estimate=project.get("last_estimate"),
        design_id=design_id,
    )
    report_url = f"/storage/reports/{out_path.name}"
    project["report_url"] = report_url
    save_project(project)
    return {"report_url": report_url}
