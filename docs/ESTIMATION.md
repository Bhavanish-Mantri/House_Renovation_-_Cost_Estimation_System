# Estimation Methodology & Formulas

## 1. Surface Area & Length
- **Width × Height**: `gross_area_sqft = width_ft * height_ft`, `net_area_sqft = max(0, gross_area_sqft - opening_area_sqft)`
- **Direct Area**: `net_area_sqft = max(0, direct_area_sqft - opening_area_sqft)`
- **Railing (Running Feet)**: `net_length_ft = length_ft`

## 2. Scale Calibration
When the user draws a 2-point line of `pixel_length` over a known reference `ref_ft` (default 7 ft door):
- `feet_per_pixel = ref_ft / pixel_length`
- Bounding-box dimensions of each polygon are multiplied by `feet_per_pixel` to prefill `width_ft` and `height_ft` with `measurement_source = "calibrated-estimate"`.

## 3. Material Quantities & Wastage
- **Coverage-based (Paint)**:
  `base_quantity = (net_area_sqft * coats) / coverage_sqft_per_unit`
  `calculated_quantity = base_quantity * (1 + wastage_percent / 100)`
  `purchase_quantity = ceil(calculated_quantity)`
- **Wall tile (coverage per piece)**:
  `pieces = (net_area_sqft / 4.0 sq.ft. per piece) * (1 + wastage_percent / 100)`
  Round the calculated number of pieces up to a whole piece for purchase.
- **Area-based (Stone, Texture, Wood Panel)**:
  `calculated_quantity = net_area_sqft * (1 + wastage_percent / 100)`
- **Length-based (Railings)**:
  `calculated_quantity = net_length_ft * (1 + wastage_percent / 100)`

## 4. Costs & Category Totals
- `material_cost = purchase_quantity * material_rate`
- `labour_cost = net_measure * labour_rate`
- `line_total = material_cost + labour_cost`
- `category_totals`: sums `material_cost`, `labour_cost`, and `line_total` grouped by material category (`wall`, `railing`, etc.).
- `grand_total = subtotal + (subtotal * tax_percent / 100) + other_costs`

## 5. Worked Example (Exterior Paint)
- Net area: `20 × 12 - 32 = 208 sq.ft.`, Coats: `2`, Coverage: `80 sq.ft./L`, Wastage: `10%`, Rate: `₹500/L`, Labour: `₹25/sq.ft.`
- `calculated_quantity = ((208 * 2) / 80) * 1.10 = 5.72 L` → `purchase_quantity = 6 L`
- `material_cost = 6 * 500 = ₹3,000`, `labour_cost = 208 * 25 = ₹5,200`, `line_total = ₹8,200`

## 6. Worked Example (Exterior Wall Tile)
- Net area: `208 sq.ft.`, coverage: `4.0 sq.ft. per piece`, wastage: `10%`.
- `pieces = (208 / 4.0) * 1.10 = 57.2` → `purchase_quantity = 58 pieces`.
- Material: `58 * ₹360 = ₹20,880`; labour: `208 * ₹35 = ₹7,280`; line total: `₹28,160`.

## 7. Worked Example (Glass Railing)
- Net length: `30 r.ft.`, wastage: `5%`.
- `calculated_quantity = 30 * 1.05 = 31.5 r.ft.`
- Material: `31.5 * ₹1,400 = ₹44,100`; labour: `30 * ₹180 = ₹5,400`; line total: `₹49,500`.

## 8. Limitations
- Single-photo perspective distortion causes ±15–25% error in calibrated estimates.
- Sample rates are advisory placeholders only.
