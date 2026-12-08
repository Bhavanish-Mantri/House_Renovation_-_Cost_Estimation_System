# API Specification

Base URL: `http://localhost:8000`

## Health

### GET /api/health

Response:
```json
{
  "status": "ok",
  "service": "exterior-renovation-api"
}
```

## Projects

### POST /api/projects

Content type: `multipart/form-data`

Fields:
- `image`: required JPG, PNG, or WebP image.
- `project_name`: optional form value.

Response includes the generated project ID, project name, image URL and dimensions, plus `quality_warnings`:
```json
{
  "project_id": "proj-0123456789",
  "project_name": "Front Facade",
  "image_url": "/storage/uploads/proj-0123456789.jpg",
  "image_width": 1600,
  "image_height": 1200,
  "quality_warnings": []
}
```

Uploads are limited to 15 MB and a minimum size of 320 × 240 pixels. Unsupported types return 415, oversized files return 413, and invalid, undersized, or rejected-quality images return 400.

### GET /api/projects

Returns an array of project summaries with `project_id`, `project_name`, `image_url`, `image_width`, `image_height`, and `created_at`.

### GET /api/projects/{project_id}

Returns project details: `project_id`, `project_name`, `image_url`, `image_width`, `image_height`, `preview_url`, `designs`, `regions`, `rate_overrides`, `quality_warnings`, and `created_at`. Missing projects return 404. Each region includes its ID, name, category, polygon, material/style values, visibility, and suggested status.

`rate_overrides` is an object keyed by material ID. It contains project-specific `rate`, `coverage`, `wastage_percent`, and/or `labour_rate` values saved by the estimate endpoint.

### POST /api/projects/{project_id}/regions

Request:
```json
{
  "regions": [
    {
      "region_id": "region-1",
      "name": "Front wall",
      "category": "wall",
      "polygon": [[100, 100], [700, 100], [700, 600], [100, 600]],
      "material_id": "paint-exterior",
      "visible": true,
      "suggested": false
    }
  ]
}
```

`region_id`, `name`, and a polygon with at least three points are required. The endpoint creates masks and saves the regions.

Response:
```json
{
  "project_id": "proj-0123456789",
  "regions_saved": 1
}
```

### POST /api/projects/{project_id}/suggest-regions

No request body. Returns an approximate-proposal note and `regions` array for the project image:
```json
{
  "project_id": "proj-0123456789",
  "note": "Suggested regions are approximate OpenCV proposals. Please review, edit, or redraw as needed.",
  "regions": []
}
```

### POST /api/projects/{project_id}/measure

Request:
```json
{
  "point1": [100, 100],
  "point2": [100, 300],
  "real_length_ft": 7.0
}
```

`point1` and `point2` are `[x, y]` image coordinates. `real_length_ft` defaults to 7.0. The response includes `feet_per_pixel`, the reference length, a perspective warning, and measured region dimensions (`width_ft`, `height_ft`, `area_sqft`, and `source`). Invalid points or scale return 400.

### POST /api/projects/{project_id}/deduct-openings

No request body. Requires prior scale calibration; otherwise returns 400. Response contains a `deductions` object mapping non-window/door region IDs to detected opening-overlap areas in square feet.

## Materials

### GET /api/materials

Returns a read-only sample catalog and a note that project-specific rates can be customized in the Estimate step:
```json
{
  "note": "Read-only sample rates for demonstration only. Customize rates per project in the Estimate step.",
  "materials": []
}
```

## Preview

### POST /api/projects/{project_id}/preview

Request:
```json
{
  "region_materials": [
    {
      "region_id": "region-1",
      "material_id": "paint-exterior",
      "color": "#D8C7A6",
      "texture": "smooth"
    }
  ],
  "design_id": "option-a",
  "design_name": "Option A"
}
```

`design_id` and `design_name` are optional; they default to `option-a` and `Option A`. The response contains `preview_url`, `design_id`, and the saved `designs` list. Each design contains `design_id`, `name`, `region_materials`, `preview_url`, and the server-local `preview_path`.

## Estimate

### POST /api/projects/{project_id}/estimate

Request:
```json
{
  "regions": [
    {
      "region_id": "region-1",
      "region_name": "Front wall",
      "material_id": "paint-exterior",
      "measurement_type": "area",
      "measurement_source": "user-entered",
      "width_ft": 20,
      "height_ft": 12,
      "opening_area_sqft": 32,
      "direct_area_sqft": null,
      "length_ft": null,
      "coats": 2
    }
  ],
  "overrides": {
    "paint-exterior": {
      "rate": 500,
      "coverage": 80,
      "wastage_percent": 10,
      "labour_rate": 25
    }
  },
  "tax_percent": 0,
  "other_costs": 0
}
```

`measurement_type` supports area, direct area, or length measurements. Region dimensions, deductions, and lengths are non-negative; override rates are non-negative, coverage is positive, and wastage and tax percentages are limited to 0–100.

The response contains `line_items`, `category_totals`, `subtotal`, `tax_percent`, `tax_amount`, `other_costs`, `grand_total`, `warnings`, and `disclaimer`. Each line item includes the region and material details, measurement and source, formula, quantity, material and labour rates/costs, and line total. `category_totals` maps each category to `material_cost`, `labour_cost`, and `total`. Submitted overrides are saved to the project and returned as `rate_overrides` by the project-detail endpoint.

## Report

### POST /api/projects/{project_id}/report

The request body is optional. When provided, it may select a design:
```json
{
  "design_id": "option-a"
}
```

Response:
```json
{
  "report_url": "/storage/reports/proj-0123456789-report.pdf"
}
```

## Stored files and errors

Files under `/storage` are served as static files, including uploaded images, masks, previews, and reports. Project endpoints return 404 when the project does not exist. FastAPI request-model validation errors use its standard 422 response.
