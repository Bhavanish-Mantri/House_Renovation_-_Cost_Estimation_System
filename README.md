# AI-Based Exterior House Renovation & Cost Estimation System

A full-stack pre-construction planning assistant built with **React + Vite** and **Python FastAPI**.

## Implemented Features
- **Upload & Quality Check**: Drag/drop or browse JPG, PNG, or WebP photos (min 320×240, max 15 MB) with EXIF orientation normalization, Laplacian blur detection, brightness validation, and retake guidance.
- **Surface Identification**: Interactive HTML5 Canvas for polygon drawing in original image pixel coordinates, plus OpenCV-based **Suggest Regions** and **Calibrate Scale**. Suggestions approximately cover the facade, windows, doors, pillars, and parapet/railing bands; draw balconies, roof edges, and gates manually.
- **Material Selection**: Read-only default material catalog (`Exterior Paint`, `Texture Finish`, `Stone Cladding`, `Exterior Wall Tile`, `Wood-Look Exterior Panel`, `Metal Railing`, `Glass Railing`) with color tint and texture selection.
- **Design Variants & Preview**: Save and switch between multiple design options (`Option A`, `Option B`, `Option C`) with side-by-side and slider comparison. The preview is a masked texture/color overlay, not photorealistic rendering.
- **Measurements & Estimation**: Prefills approximate calibrated dimensions or accepts user-entered width × height, direct area, or running feet for railings, opening deductions, per-project rate overrides, category totals, and grand total. Measurements from a single photo are approximate (about ±15–25%).
- **PDF Report**: ReportLab PDF containing original & selected design images, wrapped itemized table, quantity formulas, category totals, assumptions, and limitations.

## Setup & Run

### Windows (PowerShell)
**Backend:**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
**Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

### macOS / Linux
**Backend:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** (API docs at **http://127.0.0.1:8000/docs**).

## Demo Steps
1. Upload a clear, daylight front-facing house photo.
2. Click **Suggest Regions** for approximate facade, window, door, pillar, and parapet/railing-band regions. Draw balconies, roof edges, and gates manually. Optionally use **Calibrate Scale** on a 7 ft door.
3. Assign materials, colors, and textures to each region.
4. Render **Option A** and **Option B**, then compare with the slider.
5. Review measurements, adjust per-project rates if needed, and calculate the estimate.
6. Generate the selected design preview before generating and downloading the PDF report.

## Testing and limitations

Run the backend tests from PowerShell:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest -v
deactivate
```
Result: **12 passed**.

Run `npm run build` from `frontend`; the production build succeeds.

- The preview is a texture/colour overlay, not photorealistic.
- Automatic suggestion covers the facade, windows, doors, pillars, and parapet/railing bands; balconies, roof edges, and gates are drawn manually.
- Single-photo measurements are approximate (about +/-15-25%).
- Rates in `materials.json` are sample values.
- Storage is local JSON with no accounts or authentication.
