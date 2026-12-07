# AI-Based Exterior House Renovation & Cost Estimation System

A full-stack pre-construction planning assistant built with **React + Vite** and **Python FastAPI**.

## Implemented Features
- **Upload & Quality Check**: Drag/drop or browse JPG, PNG, or WebP photos (min 320×240, max 15 MB) with EXIF orientation normalization, Laplacian blur detection, brightness validation, and retake guidance.
- **Surface Identification**: Interactive HTML5 Canvas for polygon drawing in original image pixel coordinates, plus OpenCV GrabCut-based **Suggest Regions** (approximate, user-editable) and **Calibrate Scale** (2-point reference line, e.g., 7 ft door).
- **Material Selection**: Read-only default material catalog (`Exterior Paint`, `Texture Finish`, `Stone Cladding`, `Exterior Wall Tile`, `Wood-Look Exterior Panel`, `Metal Railing`, `Glass Railing`) with color tint and texture selection.
- **Design Variants & Preview**: Save and switch between multiple design options (`Option A`, `Option B`, `Option C`) with side-by-side and slider comparison. Uses OpenCV + NumPy masked luminance-preserving texture blending while keeping unselected pixels unchanged.
- **Measurements & Estimation**: Prefills calibrated dimensions (with ±15–25% perspective warning) or accepts user-entered width × height, direct area, or running feet for railings, opening deductions, per-project rate overrides, category totals, and grand total.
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

## Running Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## Demo Steps
1. Upload a clear, daylight front-facing house photo.
2. Click **Suggest Regions** or draw polygons manually; optionally use **Calibrate Scale** on a 7 ft door.
3. Assign materials, colors, and textures to each region.
4. Render **Option A** (and optionally **Option B**), then compare with the slider.
5. Review measurements, adjust per-project rates if needed, and calculate the estimate.
6. Select a design variant and download the PDF report.

## Limitations
- **Approximate Visualization**: Masked texture/color blending is not photorealistic AI diffusion/inpainting.
- **Single-Photo Perspective Error**: Scale calibration from one photo is approximate (±15–25% for frontal photos).
- **Sample Rates**: Default rates in `materials.json` are sample values, not verified local market prices.
- **Local JSON Storage & No Auth**: Suitable for single-node MVP; production multi-user deployment would require a database (e.g., PostgreSQL), authentication, object storage (S3/GCS), background job queues, and optional SAM/diffusion models.
