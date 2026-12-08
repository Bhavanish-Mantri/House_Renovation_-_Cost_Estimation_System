# System Architecture

## 1. High-level architecture

```mermaid
flowchart TB
    UI["React + Vite Frontend"] -->|REST / JSON + Multipart| API["FastAPI Backend"]
    API --> UP["Upload & Quality Check (OpenCV/Pillow)"]
    API --> REG["Region & Mask Service (GrabCut + fillPoly)"]
    API --> REN["Preview Renderer (Luminance + Tileable Textures)"]
    API --> EST["Estimation Engine (Quantities + Category Totals)"]
    API --> PDF["PDF Report Service (ReportLab)"]
    UP & REG & REN & EST & PDF --> ST["Local Storage (uploads, masks, previews, reports, projects JSON)"]
```

## 2. User workflow

```mermaid
flowchart LR
    A["1. Upload & Quality Check"] --> B["2. Mark / Suggest Regions & Calibrate Scale"]
    B --> C["3. Assign Materials & Colors"]
    C --> D["4. Render Design Variants (up to 5) & Compare"]
    D --> E["5. Enter/Verify Measurements & Per-Project Rates"]
    E --> F["6. Download Itemized PDF Report"]
```

## 3. Component responsibilities

### Frontend
- Upload photos, draw and review regions, assign materials, compare previews, enter measurements and rates, and generate PDF reports.

### Backend
- Validate and store uploads, persist project and region data, suggest regions, calibrate measurements, render material overlays, calculate estimates, and generate reports.

## 4. Data flow
1. Frontend uploads image to POST /api/projects.
2. Backend validates and stores image; returns project ID and dimensions.
3. Frontend draws regions using original-image coordinate system.
4. Frontend sends region polygons and material IDs to backend.
5. Backend creates binary masks and saves region metadata.
6. Frontend requests preview; backend applies materials inside masks.
7. User enters dimensions and rate overrides.
8. Frontend submits estimate request; backend returns line items and totals.
9. Frontend requests PDF; backend generates and returns a downloadable file.

## 5. Image coordinate handling
The editor may display a scaled image. Convert pointer coordinates to original image coordinates:
original_x = displayed_x * original_width / displayed_width
original_y = displayed_y * original_height / displayed_height

Store polygons in original pixel coordinates. When rendering, create masks at original image width and height. Do not store CSS pixel coordinates.

## 6. Request handling

Uploads accept JPEG, PNG, and WebP files up to 15 MB and at least 320 × 240 pixels. The server generates project IDs and upload filenames; project IDs are sanitized before use in JSON filenames, and project routes return 404 when a project is not found. CORS allows the origins listed in `CORS_ORIGINS`, which defaults to the local Vite frontend origins. Project records are stored as local JSON, while uploaded images, masks, previews, and reports are stored on the local filesystem.
