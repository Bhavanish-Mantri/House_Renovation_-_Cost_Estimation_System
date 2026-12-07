import { useState } from "react";
import { generatePreview, resolveStorageUrl, saveRegions } from "../services/api";

const DEFAULT_OPTIONS = [
  { id: "option-a", name: "Option A" },
  { id: "option-b", name: "Option B" },
  { id: "option-c", name: "Option C" },
  { id: "option-d", name: "Option D" },
  { id: "option-e", name: "Option E" },
];

export default function PreviewStep({
  project,
  regions,
  designs,
  selectedDesignId,
  onDesignUpdated,
  onSelectDesign,
  onNext,
}) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [viewMode, setViewMode] = useState("side-by-side");
  const [sliderPos, setSliderPos] = useState(50);
  const [customNames, setCustomNames] = useState({});

  const activeDesign = designs.find((d) => d.design_id === selectedDesignId);
  const previewUrl = activeDesign?.preview_url || project?.preview_url || "";
  const currentName =
    customNames[selectedDesignId] ??
    activeDesign?.name ??
    DEFAULT_OPTIONS.find((o) => o.id === selectedDesignId)?.name ??
    "Option A";

  async function handleGenerate() {
    setError("");
    setLoading(true);
    try {
      await saveRegions(project.project_id, regions);
      const regionMaterials = regions
        .filter((r) => r.material_id)
        .map((r) => ({
          region_id: r.region_id,
          material_id: r.material_id,
          color: r.color || "#D8C7A6",
          texture: r.texture || "smooth",
        }));
      const res = await generatePreview(project.project_id, regionMaterials, selectedDesignId, currentName);
      onDesignUpdated(res.designs || []);
    } catch (err) {
      setError(err.message || "Failed to generate preview.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
        <div>
          <h3 style={{ margin: 0 }}>Redesigned Preview (Approximate Visualization)</h3>
          <p className="muted" style={{ margin: "0.2rem 0 0" }}>
            Preview uses masked texture/color blending (up to 5 design options); actual finish may vary.
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
          <select
            value={selectedDesignId}
            onChange={(e) => onSelectDesign(e.target.value)}
            aria-label="Design variant"
            style={{ padding: "0.45rem 0.65rem", borderRadius: "6px", border: "1px solid var(--border)" }}
          >
            {DEFAULT_OPTIONS.map((o) => {
              const saved = designs.find((d) => d.design_id === o.id);
              const label = customNames[o.id] || saved?.name || o.name;
              return (
                <option key={o.id} value={o.id}>
                  {label} {saved ? "(Saved)" : ""}
                </option>
              );
            })}
          </select>

          <input
            type="text"
            value={currentName}
            onChange={(e) => setCustomNames((prev) => ({ ...prev, [selectedDesignId]: e.target.value }))}
            aria-label="Rename design option"
            placeholder="Design name"
            style={{ padding: "0.45rem 0.65rem", borderRadius: "6px", border: "1px solid var(--border)", width: "130px" }}
          />

          <button className="btn btn-primary" onClick={handleGenerate} disabled={loading}>
            {loading ? "Rendering..." : activeDesign ? "Regenerate Option" : "Save & Render Option"}
          </button>

          {previewUrl && (
            <button
              className="btn"
              onClick={() => setViewMode((m) => (m === "side-by-side" ? "slider" : "side-by-side"))}
            >
              {viewMode === "side-by-side" ? "Slider Compare" : "Side-by-Side"}
            </button>
          )}

          <button className="btn btn-secondary" onClick={onNext}>
            Enter Measurements →
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error" style={{ marginTop: "1rem" }}>{error}</div>}

      {viewMode === "slider" && previewUrl ? (
        <div style={{ marginTop: "1rem" }}>
          <div style={{ position: "relative", maxWidth: "820px", margin: "0 auto", overflow: "hidden", borderRadius: "6px", border: "1px solid var(--border)" }}>
            <img src={resolveStorageUrl(project.image_url)} alt="Original" style={{ width: "100%", display: "block" }} />
            <div
              style={{
                position: "absolute",
                top: 0,
                left: 0,
                width: `${sliderPos}%`,
                height: "100%",
                overflow: "hidden",
              }}
            >
              <img
                src={resolveStorageUrl(`${previewUrl}?t=${designs.length}`)}
                alt="Redesigned"
                style={{ width: "820px", maxWidth: "none", height: "100%", objectFit: "cover", display: "block" }}
              />
            </div>
          </div>
          <div style={{ maxWidth: "820px", margin: "0.6rem auto 0", display: "flex", alignItems: "center", gap: "0.75rem" }}>
            <span className="muted">Original</span>
            <input
              type="range"
              min="0"
              max="100"
              value={sliderPos}
              onChange={(e) => setSliderPos(Number(e.target.value))}
              style={{ flex: 1 }}
            />
            <span className="muted">Redesigned ({sliderPos}%)</span>
          </div>
        </div>
      ) : (
        <div className="grid-2" style={{ marginTop: "1rem" }}>
          <div>
            <div style={{ fontWeight: 600, marginBottom: "0.4rem" }}>Original House Photo</div>
            <img
              src={resolveStorageUrl(project.image_url)}
              alt="Original"
              style={{ width: "100%", borderRadius: "6px", border: "1px solid var(--border)" }}
            />
          </div>
          <div>
            <div style={{ fontWeight: 600, marginBottom: "0.4rem" }}>
              Redesigned Preview ({currentName})
            </div>
            {previewUrl ? (
              <img
                src={resolveStorageUrl(`${previewUrl}?t=${designs.length}`)}
                alt="Redesigned preview"
                style={{ width: "100%", borderRadius: "6px", border: "1px solid var(--border)" }}
              />
            ) : (
              <div
                style={{
                  height: "280px",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  background: "var(--surface-alt)",
                  borderRadius: "6px",
                  border: "1px dashed var(--border)",
                }}
              >
                <span className="muted">Click "Save & Render Option" to generate this design variant.</span>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
