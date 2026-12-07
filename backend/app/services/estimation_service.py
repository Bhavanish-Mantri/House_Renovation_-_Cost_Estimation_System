import math
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RegionEstimateInput(BaseModel):
    region_id: str
    region_name: Optional[str] = None
    material_id: str
    measurement_type: str = "area"  # "area" | "direct_area" | "length"
    measurement_source: str = "user-entered"  # "user-entered" | "calibrated-estimate" | "assumed"
    width_ft: Optional[float] = Field(default=None, ge=0)
    height_ft: Optional[float] = Field(default=None, ge=0)
    opening_area_sqft: float = Field(default=0.0, ge=0)
    direct_area_sqft: Optional[float] = Field(default=None, ge=0)
    length_ft: Optional[float] = Field(default=None, ge=0)
    coats: int = Field(default=2, ge=1, le=10)


class MaterialOverride(BaseModel):
    rate: Optional[float] = Field(default=None, ge=0)
    coverage: Optional[float] = Field(default=None, gt=0)
    wastage_percent: Optional[float] = Field(default=None, ge=0, le=100)
    labour_rate: Optional[float] = Field(default=None, ge=0)


class EstimateRequest(BaseModel):
    regions: List[RegionEstimateInput]
    overrides: Dict[str, MaterialOverride] = {}
    tax_percent: float = Field(default=0.0, ge=0, le=100)
    other_costs: float = Field(default=0.0, ge=0)


def calculate_project_estimate(
    request: EstimateRequest,
    materials_catalog: List[Dict[str, Any]],
    region_names_map: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    mat_by_id = {m["material_id"]: m for m in materials_catalog}
    region_names_map = region_names_map or {}

    line_items: List[Dict[str, Any]] = []
    category_totals: Dict[str, Dict[str, float]] = {}
    warnings: List[str] = []
    subtotal = 0.0

    for reg in request.regions:
        mat = mat_by_id.get(reg.material_id)
        if not mat:
            raise ValueError(f"Unknown material_id '{reg.material_id}' for region '{reg.region_id}'.")

        override = request.overrides.get(reg.material_id)
        rate = override.rate if (override and override.rate is not None) else float(mat["rate"])
        coverage = (
            override.coverage
            if (override and override.coverage is not None)
            else (float(mat["coverage"]) if mat.get("coverage") else None)
        )
        wastage_pct = (
            override.wastage_percent
            if (override and override.wastage_percent is not None)
            else float(mat["wastage_percent"])
        )
        labour_rate = (
            override.labour_rate
            if (override and override.labour_rate is not None)
            else float(mat["labour_rate"])
        )

        mode = mat.get("measurement_mode", "area")
        unit = mat["unit"]
        labour_unit = mat.get("labour_unit", "sq.ft.")
        supports_coats = bool(mat.get("supports_coats", False))

        gross_measure = 0.0
        net_measure = 0.0
        opening_deduction = 0.0
        coats_used = reg.coats if supports_coats else None

        if mode == "length" or reg.measurement_type == "length":
            length_val = reg.length_ft or 0.0
            gross_measure = length_val
            net_measure = length_val
            calculated_qty = net_measure * (1.0 + wastage_pct / 100.0)
            purchase_qty = round(calculated_qty, 2)
            formula = f"{net_measure:.2f} r.ft. * (1 + {wastage_pct:.1f}%)"
            measure_unit = "r.ft."
        else:
            if reg.direct_area_sqft is not None and reg.measurement_type == "direct_area":
                gross_measure = reg.direct_area_sqft
            elif reg.width_ft is not None and reg.height_ft is not None:
                gross_measure = reg.width_ft * reg.height_ft
            elif reg.direct_area_sqft is not None:
                gross_measure = reg.direct_area_sqft
            else:
                gross_measure = 0.0
                warnings.append(f"Region '{reg.region_id}' has no dimensions entered; area treated as 0.")

            opening_deduction = reg.opening_area_sqft or 0.0
            net_measure = max(0.0, gross_measure - opening_deduction)
            measure_unit = "sq.ft."

            if mode == "coverage" and coverage:
                coats_for_quantity = reg.coats if supports_coats else 1
                base_qty = (net_measure * coats_for_quantity) / coverage
                calculated_qty = base_qty * (1.0 + wastage_pct / 100.0)
                purchase_qty = float(math.ceil(calculated_qty)) if calculated_qty > 0 else 0.0
                if supports_coats:
                    formula = (
                        f"(({net_measure:.2f} sq.ft. * {reg.coats} coats) / {coverage:.1f}) "
                        f"* (1 + {wastage_pct:.1f}%)"
                    )
                else:
                    formula = (
                        f"({net_measure:.2f} sq.ft. / {coverage:.1f} sq.ft. per piece) "
                        f"* (1 + {wastage_pct:.1f}%)"
                    )
            else:
                calculated_qty = net_measure * (1.0 + wastage_pct / 100.0)
                purchase_qty = round(calculated_qty, 2)
                formula = f"{net_measure:.2f} sq.ft. * (1 + {wastage_pct:.1f}%)"

        material_cost = round(purchase_qty * rate, 2)
        labour_cost = round(net_measure * labour_rate, 2)
        line_total = round(material_cost + labour_cost, 2)
        subtotal += line_total

        cat = mat.get("category", "other")
        if cat not in category_totals:
            category_totals[cat] = {"material_cost": 0.0, "labour_cost": 0.0, "total": 0.0}
        category_totals[cat]["material_cost"] = round(category_totals[cat]["material_cost"] + material_cost, 2)
        category_totals[cat]["labour_cost"] = round(category_totals[cat]["labour_cost"] + labour_cost, 2)
        category_totals[cat]["total"] = round(category_totals[cat]["total"] + line_total, 2)

        line_items.append(
            {
                "region_id": reg.region_id,
                "region_name": reg.region_name or region_names_map.get(reg.region_id, reg.region_id),
                "material_id": reg.material_id,
                "material_name": mat["name"],
                "measurement_source": reg.measurement_source,
                "measure_unit": measure_unit,
                "gross_measure": round(gross_measure, 2),
                "opening_deduction": round(opening_deduction, 2),
                "net_measure": round(net_measure, 2),
                "coats": coats_used,
                "coverage": coverage,
                "wastage_percent": wastage_pct,
                "calculated_quantity": round(calculated_qty, 2),
                "purchase_quantity": purchase_qty,
                "material_unit": unit,
                "material_rate": rate,
                "material_cost": material_cost,
                "labour_rate": labour_rate,
                "labour_unit": labour_unit,
                "labour_cost": labour_cost,
                "line_total": line_total,
                "formula": formula,
            }
        )

    subtotal = round(subtotal, 2)
    tax_amount = round(subtotal * (request.tax_percent / 100.0), 2)
    other_costs = round(request.other_costs, 2)
    grand_total = round(subtotal + tax_amount + other_costs, 2)

    return {
        "line_items": line_items,
        "category_totals": category_totals,
        "subtotal": subtotal,
        "tax_percent": request.tax_percent,
        "tax_amount": tax_amount,
        "other_costs": other_costs,
        "grand_total": grand_total,
        "warnings": warnings,
        "disclaimer": (
            "Values are approximate planning estimates based on user-provided measurements and editable sample rates. "
            "Actual quantities and costs may vary due to site conditions, surface preparation, material brand, "
            "local labour rates, transport, taxes and contractor practices. Verify measurements and quotations with "
            "a qualified professional before construction."
        ),
    }
