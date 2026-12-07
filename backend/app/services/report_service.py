from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.config import REPORTS_DIR


def generate_project_pdf(
    project: Dict[str, Any],
    estimate: Optional[Dict[str, Any]] = None,
    design_id: Optional[str] = None,
) -> Path:
    project_id = project["project_id"]
    safe_proj = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
    out_path = REPORTS_DIR / f"{safe_proj}-report.pdf"

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=32,
        leftMargin=32,
        topMargin=32,
        bottomMargin=32,
    )
    styles = getSampleStyleSheet()
    cell_style = styles["BodyText"]
    cell_style.fontSize = 7.5
    cell_style.leading = 9.5

    elements = []
    elements.append(Paragraph("Exterior House Renovation & Cost Estimation Report", styles["Title"]))
    elements.append(Spacer(1, 6))
    elements.append(
        Paragraph(
            f"<b>Project:</b> {project.get('project_name', project_id)} &nbsp;|&nbsp; "
            f"<b>ID:</b> {project_id} &nbsp;|&nbsp; "
            f"<b>Generated:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 12))

    # Select design preview path
    prev_path = project.get("preview_path")
    design_label = "Redesigned Preview (Approximate)"
    if design_id and project.get("designs"):
        for d in project["designs"]:
            if d.get("design_id") == design_id:
                prev_path = d.get("preview_path") or prev_path
                design_label = f"Design: {d.get('name', design_id)} (Approximate)"
                break

    orig_path = project.get("image_path")
    img_row = []
    img_labels = []
    original_exists = bool(orig_path and Path(orig_path).exists())
    preview_exists = bool(prev_path and Path(prev_path).exists())
    if original_exists:
        img_row.append(RLImage(orig_path, width=3.2 * inch, height=2.2 * inch, kind="proportional"))
        img_labels.append("Original House Photo")
    if preview_exists:
        img_row.append(RLImage(prev_path, width=3.2 * inch, height=2.2 * inch, kind="proportional"))
        img_labels.append(design_label)

    if img_row:
        img_table = Table([img_labels, img_row], colWidths=[3.4 * inch] * len(img_row))
        img_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONTSIZE", (0, 0), (-1, 0), 9),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ]
            )
        )
        elements.append(img_table)
        elements.append(Spacer(1, 12))

    if not preview_exists:
        elements.append(
            Paragraph(
                "Redesigned preview not generated yet. Generate a preview in Step 4 and download the report again.",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 12))

    if estimate and estimate.get("line_items"):
        elements.append(Paragraph("Itemized Quantity & Cost Breakdown", styles["Heading2"]))
        elements.append(Spacer(1, 6))

        table_data = [
            [
                "Region",
                "Material",
                "Net Measure",
                "Formula",
                "Qty (Purchase)",
                "Mat. Cost",
                "Lab. Cost",
                "Total (INR)",
            ]
        ]
        for item in estimate["line_items"]:
            table_data.append(
                [
                    Paragraph(str(item["region_name"]), cell_style),
                    Paragraph(str(item["material_name"]), cell_style),
                    Paragraph(f"{item['net_measure']} {item['measure_unit']}<br/>({item['measurement_source']})", cell_style),
                    Paragraph(str(item["formula"]), cell_style),
                    Paragraph(f"{item['calculated_quantity']} -> <b>{item['purchase_quantity']} {item['material_unit']}</b>", cell_style),
                    f"{item['material_cost']:,.2f}",
                    f"{item['labour_cost']:,.2f}",
                    f"{item['line_total']:,.2f}",
                ]
            )

        table_data.append(["", "", "", "", "", "", "Subtotal", f"{estimate['subtotal']:,.2f}"])
        if estimate.get("tax_amount", 0) > 0:
            table_data.append(
                ["", "", "", "", "", "", f"Tax ({estimate['tax_percent']}%)", f"{estimate['tax_amount']:,.2f}"]
            )
        if estimate.get("other_costs", 0) > 0:
            table_data.append(["", "", "", "", "", "", "Other Costs", f"{estimate['other_costs']:,.2f}"])
        table_data.append(["", "", "", "", "", "", "Grand Total", f"INR {estimate['grand_total']:,.2f}"])

        t = Table(
            table_data,
            colWidths=[0.75 * inch, 0.8 * inch, 0.8 * inch, 1.3 * inch, 0.85 * inch, 0.65 * inch, 0.9 * inch, 1.2 * inch],
            repeatRows=1,
        )
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f6f5b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (5, 1), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (6, -1), (-1, -1), "Helvetica-Bold"),
                    ("BACKGROUND", (6, -1), (-1, -1), colors.HexColor("#e9f6f0")),
                ]
            )
        )
        elements.append(t)
        elements.append(Spacer(1, 10))

        # Category totals
        cat_totals = estimate.get("category_totals") or {}
        if cat_totals:
            elements.append(Paragraph("Category Totals", styles["Heading3"]))
            cat_rows = [["Category", "Material Cost (INR)", "Labour Cost (INR)", "Category Total (INR)"]]
            for cat, vals in cat_totals.items():
                cat_rows.append(
                    [
                        cat.capitalize(),
                        f"{vals['material_cost']:,.2f}",
                        f"{vals['labour_cost']:,.2f}",
                        f"{vals['total']:,.2f}",
                    ]
                )
            ct = Table(cat_rows, colWidths=[1.8 * inch, 1.7 * inch, 1.7 * inch, 1.8 * inch])
            ct.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5f8a")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ]
                )
            )
            elements.append(ct)
            elements.append(Spacer(1, 12))
    else:
        elements.append(
            Paragraph(
                "No estimate was calculated yet. Run the Estimate step to include itemized quantities and costs.",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 12))

    elements.append(Paragraph("Assumptions & Limitations", styles["Heading3"]))
    calib = project.get("calibration")
    if calib and calib.get("feet_per_pixel"):
        elements.append(
            Paragraph(
                f"<b>Scale Calibration Reference:</b> {calib.get('real_length_ft')} ft reference line "
                f"(1 px ≈ {calib['feet_per_pixel']:.4f} ft).",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 4))
    disclaimer_text = (estimate or {}).get(
        "disclaimer",
        "Values are approximate planning estimates based on user-provided or calibrated measurements and editable sample rates.",
    )
    limitations_text = (
        "Limitations: (1) Visual previews use masked texture/color blending, not photorealistic AI rendering. "
        "(2) Single-photo scale calibration is subject to perspective distortion (+/-15-25% even on frontal photos). "
        "(3) Sample rates are for planning only and are not verified contractor quotations."
    )
    elements.append(Paragraph(disclaimer_text, styles["Normal"]))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph(limitations_text, styles["Normal"]))

    doc.build(elements)
    return out_path
