import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytest

from reportlab.platypus import Paragraph

from app.routes.materials import load_materials
from app.services.estimation_service import (
    EstimateRequest,
    MaterialOverride,
    RegionEstimateInput,
    calculate_project_estimate,
)
from app.services.mask_service import create_region_mask
from app.services.measure_service import (
    compute_opening_overlap_sqft,
    feet_per_pixel,
    polygon_area_px,
    region_dimensions,
)
from app.services.render_service import render_project_preview
from app.services.report_service import generate_project_pdf
from app.services import report_service
from app.services.suggest_service import check_image_quality, suggest_facade_regions


def test_paint_wastage_coats_and_category_totals():
    req = EstimateRequest(
        regions=[
            RegionEstimateInput(
                region_id="r1",
                region_name="Front Wall",
                material_id="paint-exterior",
                measurement_type="area",
                width_ft=20,
                height_ft=12,
                opening_area_sqft=32,
                coats=2,
            ),
            RegionEstimateInput(
                region_id="r2",
                region_name="Balcony Railing",
                material_id="metal-railing",
                measurement_type="length",
                length_ft=20,
            ),
        ]
    )
    res = calculate_project_estimate(req, load_materials())
    paint = res["line_items"][0]
    assert paint["net_measure"] == 208.0
    assert paint["calculated_quantity"] == 5.72
    assert paint["purchase_quantity"] == 6.0
    assert paint["material_cost"] == 3000.0
    assert paint["labour_cost"] == 5200.0
    assert paint["line_total"] == 8200.0

    railing = res["line_items"][1]
    assert railing["measure_unit"] == "r.ft."
    assert railing["calculated_quantity"] == 21.0
    assert railing["material_cost"] == 13650.0
    assert railing["labour_cost"] == 2400.0
    assert railing["line_total"] == 16050.0

    assert res["category_totals"]["wall"]["total"] == 8200.0
    assert res["category_totals"]["railing"]["total"] == 16050.0
    assert res["grand_total"] == 24250.0


def test_coats_formula_only_applies_to_paint_materials():
    request = EstimateRequest(
        regions=[
            RegionEstimateInput(
                region_id="paint",
                material_id="paint-exterior",
                measurement_type="direct_area",
                direct_area_sqft=208,
                coats=2,
            ),
            RegionEstimateInput(
                region_id="tile",
                material_id="wall-tile",
                measurement_type="direct_area",
                direct_area_sqft=208,
                coats=2,
            ),
            RegionEstimateInput(
                region_id="stone",
                material_id="stone-cladding",
                measurement_type="direct_area",
                direct_area_sqft=208,
                coats=2,
            ),
            RegionEstimateInput(
                region_id="panel",
                material_id="wood-panel",
                measurement_type="direct_area",
                direct_area_sqft=208,
                coats=2,
            ),
        ]
    )
    line_items = calculate_project_estimate(request, load_materials())["line_items"]

    assert "2 coats" in line_items[0]["formula"]
    assert line_items[1]["formula"] == "(208.00 sq.ft. / 4.0 sq.ft. per piece) * (1 + 10.0%)"
    assert all("coats" not in item["formula"] for item in line_items[1:])


def test_unknown_material_raises_value_error():
    req = EstimateRequest(
        regions=[
            RegionEstimateInput(
                region_id="r1",
                material_id="non-existent-material",
                measurement_type="area",
                width_ft=10,
                height_ft=10,
            )
        ]
    )
    with pytest.raises(ValueError, match="Unknown material_id"):
        calculate_project_estimate(req, load_materials())


def test_zero_missing_dimensions_warning_and_opening_clamp():
    req = EstimateRequest(
        regions=[
            RegionEstimateInput(
                region_id="r-missing",
                material_id="texture-finish",
                measurement_type="area",
            ),
            RegionEstimateInput(
                region_id="r-clamped",
                material_id="stone-cladding",
                measurement_type="area",
                width_ft=5,
                height_ft=5,
                opening_area_sqft=100,
            ),
        ]
    )
    res = calculate_project_estimate(req, load_materials())
    assert len(res["warnings"]) == 1
    assert res["line_items"][0]["line_total"] == 0.0
    assert res["line_items"][1]["net_measure"] == 0.0
    assert res["line_items"][1]["line_total"] == 0.0


def test_per_project_override_does_not_modify_global_catalog():
    before = load_materials()
    orig_rate = next(m["rate"] for m in before if m["material_id"] == "paint-exterior")

    req = EstimateRequest(
        regions=[
            RegionEstimateInput(
                region_id="r1",
                material_id="paint-exterior",
                measurement_type="direct_area",
                direct_area_sqft=100,
                coats=1,
            )
        ],
        overrides={"paint-exterior": MaterialOverride(rate=999.0)},
    )
    res = calculate_project_estimate(req, before)
    assert res["line_items"][0]["material_rate"] == 999.0

    after = load_materials()
    after_rate = next(m["rate"] for m in after if m["material_id"] == "paint-exterior")
    assert after_rate == orig_rate


def test_blur_and_dark_image_rejection():
    with tempfile.TemporaryDirectory() as tmp:
        dark_path = Path(tmp) / "dark.png"
        cv2.imwrite(str(dark_path), np.zeros((400, 400, 3), dtype=np.uint8))
        q_dark = check_image_quality(str(dark_path))
        assert q_dark["ok"] is False

        blur_path = Path(tmp) / "blur.png"
        cv2.imwrite(str(blur_path), np.full((400, 400, 3), 128, dtype=np.uint8))
        q_blur = check_image_quality(str(blur_path))
        assert q_blur["ok"] is False


def test_measure_service_real_calculations():
    fpp = feet_per_pixel(140.0, 7.0)
    assert fpp == pytest.approx(0.05)

    rect = [[0, 0], [200, 0], [200, 100], [0, 100]]
    dims = region_dimensions(rect, fpp)
    assert dims["width_ft"] == 10.0
    assert dims["height_ft"] == 5.0
    assert dims["area_sqft"] == 50.0

    # Non-rectangular right triangle (base 200 px, height 100 px -> 10,000 px^2)
    tri = [[0, 0], [200, 0], [0, 100]]
    assert polygon_area_px(tri) == pytest.approx(10000.0)

    with pytest.raises(ValueError):
        feet_per_pixel(0.0, 7.0)
    with pytest.raises(ValueError):
        feet_per_pixel(100.0, -5.0)


def test_opening_deduction_overlap():
    fpp = 0.05  # 1 px = 0.05 ft -> 20 px = 1 ft
    wall = [[0, 0], [400, 0], [400, 200], [0, 200]]  # 20x10 = 200 sq.ft.
    win1 = [[40, 40], [120, 40], [120, 120], [40, 120]]  # 80x80 px = 4x4 = 16 sq.ft.
    ded = compute_opening_overlap_sqft(wall, [win1], fpp)
    assert 15.5 <= ded <= 16.5


def test_suggest_facade_regions_synthetic_and_blank():
    with tempfile.TemporaryDirectory() as tmp:
        # Synthetic facade: light sky/ground, coloured wall, 2 dark windows, 1 tall pillar
        img = np.full((500, 600, 3), 230, dtype=np.uint8)
        cv2.rectangle(img, (80, 60), (520, 440), (160, 180, 200), -1)  # wall
        cv2.rectangle(img, (130, 130), (220, 220), (30, 30, 30), -1)  # window 1
        cv2.rectangle(img, (340, 130), (430, 220), (30, 30, 30), -1)  # window 2
        cv2.rectangle(img, (265, 80), (285, 420), (90, 90, 90), -1)  # tall pillar

        synth_path = Path(tmp) / "synth.png"
        cv2.imwrite(str(synth_path), img)
        regs = suggest_facade_regions(str(synth_path))
        assert len(regs) >= 1
        ids = [r["region_id"] for r in regs]
        assert len(ids) == len(set(ids))
        for r in regs:
            for x, y in r["polygon"]:
                assert 0 <= x < 600 and 0 <= y < 500

        # Blank uniform image -> low-confidence fallback without crashing
        blank_path = Path(tmp) / "blank.png"
        cv2.imwrite(str(blank_path), np.full((300, 400, 3), 128, dtype=np.uint8))
        blank_regs = suggest_facade_regions(str(blank_path))
        assert len(blank_regs) == 1
        assert blank_regs[0]["confidence"] == "low"


def test_mask_preview_design_variants_and_pdf():
    with tempfile.TemporaryDirectory() as tmp:
        img_path = Path(tmp) / "house.png"
        img = np.full((300, 400, 3), 180, dtype=np.uint8)
        cv2.imwrite(str(img_path), img)

        proj_id = "test-proj-variants"
        mask_path = create_region_mask(
            project_id=proj_id,
            region_id="r1",
            polygon=[[80, 80], [220, 80], [220, 220], [80, 220]],
            width=400,
            height=300,
        )
        regions = [{"region_id": "r1", "name": "Wall", "visible": True, "mask_path": str(mask_path)}]

        p1 = render_project_preview(
            project_id=proj_id,
            image_path=str(img_path),
            regions=regions,
            region_materials=[{"region_id": "r1", "material_id": "stone-cladding", "color": "#8E8273", "texture": "stone"}],
            design_id="option-a",
        )
        p2 = render_project_preview(
            project_id=proj_id,
            image_path=str(img_path),
            regions=regions,
            region_materials=[{"region_id": "r1", "material_id": "paint-exterior", "color": "#2C5F8A", "texture": "smooth"}],
            design_id="option-b",
        )
        assert p1.exists() and p2.exists() and p1 != p2

        # Outside mask must remain byte-identical (180, 180, 180); inside mask must change
        rendered = cv2.imread(str(p1))
        assert tuple(rendered[10, 10]) == (180, 180, 180)
        assert tuple(rendered[150, 150]) != (180, 180, 180)

        pdf_path = generate_project_pdf(
            project={
                "project_id": proj_id,
                "project_name": "Test House",
                "image_path": str(img_path),
                "calibration": {"feet_per_pixel": 0.05, "real_length_ft": 7.0},
                "designs": [{"design_id": "option-a", "name": "Option A", "preview_path": str(p1)}],
            },
            estimate=calculate_project_estimate(
                EstimateRequest(
                    regions=[
                        RegionEstimateInput(
                            region_id="r1",
                            region_name="Wall",
                            material_id="stone-cladding",
                            width_ft=10,
                            height_ft=10,
                        )
                    ]
                ),
                load_materials(),
            ),
            design_id="option-a",
        )
        assert pdf_path.exists() and pdf_path.stat().st_size > 1000


def test_report_missing_preview_notice_and_image_pairing(tmp_path, monkeypatch):
    original_path = tmp_path / "original.png"
    preview_path = tmp_path / "preview.png"
    cv2.imwrite(str(original_path), np.full((100, 120, 3), 180, dtype=np.uint8))
    cv2.imwrite(str(preview_path), np.full((100, 120, 3), 120, dtype=np.uint8))
    monkeypatch.setattr(report_service, "REPORTS_DIR", tmp_path)

    captured_stories = []
    real_doc_template = report_service.SimpleDocTemplate

    class CapturingDocTemplate:
        def __init__(self, *args, **kwargs):
            self.doc = real_doc_template(*args, **kwargs)

        def build(self, elements):
            captured_stories.append(list(elements))
            return self.doc.build(elements)

    monkeypatch.setattr(report_service, "SimpleDocTemplate", CapturingDocTemplate)
    captured_tables = []
    real_table = report_service.Table

    def capturing_table(data, *args, **kwargs):
        captured_tables.append(data)
        return real_table(data, *args, **kwargs)

    monkeypatch.setattr(report_service, "Table", capturing_table)
    project = {
        "project_id": "preview-test",
        "image_path": str(original_path),
        "designs": [{"design_id": "option-a", "name": "Option A"}],
    }

    missing_pdf = generate_project_pdf(project, design_id="option-a")
    assert missing_pdf.exists() and missing_pdf.stat().st_size > 0
    missing_story_text = [
        element.getPlainText()
        for element in captured_stories[-1]
        if isinstance(element, Paragraph)
    ]
    assert (
        "Redesigned preview not generated yet. Generate a preview in Step 4 and download the report again."
        in missing_story_text
    )

    project["designs"][0]["preview_path"] = str(preview_path)
    paired_pdf = generate_project_pdf(project, design_id="option-a")
    assert paired_pdf.exists() and paired_pdf.stat().st_size > 0
    image_tables = [
        data
        for data in captured_tables
        if data[0] == ["Original House Photo", "Design: Option A (Approximate)"]
    ]
    assert len(image_tables) == 1
    assert len(image_tables[0][1]) == 2
    assert not any(
        isinstance(element, Paragraph)
        and "Redesigned preview not generated yet." in element.getPlainText()
        for element in captured_stories[-1]
    )


def test_report_estimate_table_has_wider_total_columns(tmp_path, monkeypatch):
    monkeypatch.setattr(report_service, "REPORTS_DIR", tmp_path)
    captured_widths = []
    real_table = report_service.Table

    def capturing_table(data, *args, **kwargs):
        if any(isinstance(row, list) and "Grand Total" in row for row in data):
            captured_widths.append(kwargs["colWidths"])
        return real_table(data, *args, **kwargs)

    monkeypatch.setattr(report_service, "Table", capturing_table)
    estimate = {
        "line_items": [
            {
                "region_name": "Wall",
                "material_name": "Paint",
                "net_measure": 10,
                "measure_unit": "sq.ft.",
                "measurement_source": "user-entered",
                "formula": "10.00 sq.ft. * (1 + 10.0%)",
                "calculated_quantity": 11,
                "purchase_quantity": 11,
                "material_unit": "litre",
                "material_cost": 100,
                "labour_cost": 50,
                "line_total": 150,
            }
        ],
        "subtotal": 100,
        "tax_percent": 0,
        "tax_amount": 0,
        "other_costs": 0,
        "grand_total": 100,
    }

    generate_project_pdf({"project_id": "table-width-test"}, estimate=estimate)

    assert len(captured_widths) == 1
    widths = captured_widths[0]
    assert widths[-2] >= 0.9 * 72
    assert widths[-1] >= 1.2 * 72
    assert sum(widths) <= (595.28 - 64)
