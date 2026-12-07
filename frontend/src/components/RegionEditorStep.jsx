import { useEffect, useRef, useState } from "react";
import { measureProject, resolveStorageUrl, saveRegions, suggestRegions } from "../services/api";

const CATEGORIES = ["wall", "window", "door", "pillar", "parapet", "railing", "balcony", "other"];

const CAT_COLORS = {
  wall: "#1f6f5b",
  window: "#2c5f8a",
  door: "#8b5a3c",
  pillar: "#7c3aed",
  parapet: "#b45309",
  railing: "#0f766e",
  balcony: "#0369a1",
  other: "#4b5563",
};

export default function RegionEditorStep({
  project,
  regions,
  onRegionsChange,
  feetPerPixel,
  onCalibrated,
  onNext,
}) {
  const canvasRef = useRef(null);
  const imgRef = useRef(null);
  const [mode, setMode] = useState("polygon"); // "polygon" | "calibrate"
  const [draftPoints, setDraftPoints] = useState([]);
  const [calibPoints, setCalibPoints] = useState([]);
  const [calibRefFt, setCalibRefFt] = useState("7");
  const [selectedId, setSelectedId] = useState(null);
  const [newCategory, setNewCategory] = useState("wall");
  const [newName, setNewName] = useState("");
  const [saving, setSaving] = useState(false);
  const [suggesting, setSuggesting] = useState(false);
  const [calibrating, setCalibrating] = useState(false);
  const [error, setError] = useState("");
  const [infoMsg, setInfoMsg] = useState("");

  useEffect(() => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.src = resolveStorageUrl(project.image_url);
    img.onload = () => {
      imgRef.current = img;
      drawCanvas();
    };
  }, [project.image_url]);

  useEffect(() => {
    drawCanvas();
  }, [regions, draftPoints, calibPoints, selectedId]);

  function drawCanvas() {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;

    canvas.width = project.image_width;
    canvas.height = project.image_height;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

    regions.forEach((reg) => {
      if (!reg.visible || reg.polygon.length < 3) return;
      const isSel = reg.region_id === selectedId;
      const stroke = CAT_COLORS[reg.category] || "#2c5f8a";
      ctx.beginPath();
      reg.polygon.forEach(([x, y], idx) => {
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.fillStyle = isSel ? "rgba(31, 111, 91, 0.35)" : "rgba(44, 95, 138, 0.20)";
      ctx.fill();
      ctx.lineWidth = isSel ? 4 : 2;
      ctx.strokeStyle = stroke;
      ctx.stroke();
    });

    if (draftPoints.length > 0) {
      ctx.beginPath();
      draftPoints.forEach(([x, y], idx) => {
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.lineWidth = 3;
      ctx.strokeStyle = "#d97706";
      ctx.stroke();
      draftPoints.forEach(([x, y]) => {
        ctx.beginPath();
        ctx.arc(x, y, 6, 0, Math.PI * 2);
        ctx.fillStyle = "#d97706";
        ctx.fill();
      });
    }

    if (calibPoints.length > 0) {
      ctx.beginPath();
      calibPoints.forEach(([x, y], idx) => {
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.lineWidth = 4;
      ctx.strokeStyle = "#b43c3c";
      ctx.stroke();
      calibPoints.forEach(([x, y]) => {
        ctx.beginPath();
        ctx.arc(x, y, 7, 0, Math.PI * 2);
        ctx.fillStyle = "#b43c3c";
        ctx.fill();
      });
    }
  }

  function handleCanvasClick(e) {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const origX = Math.round(((e.clientX - rect.left) * project.image_width) / rect.width);
    const origY = Math.round(((e.clientY - rect.top) * project.image_height) / rect.height);

    if (mode === "calibrate") {
      if (calibPoints.length >= 2) {
        setCalibPoints([[origX, origY]]);
      } else {
        setCalibPoints((prev) => [...prev, [origX, origY]]);
      }
      return;
    }

    setDraftPoints((prev) => [...prev, [origX, origY]]);
  }

  async function applyCalibration() {
    if (calibPoints.length !== 2) {
      setError("Click 2 points on a known reference (e.g., top & bottom of a 7 ft door).");
      return;
    }
    const refFt = Number(calibRefFt);
    if (!refFt || refFt <= 0) {
      setError("Enter a valid reference length in feet.");
      return;
    }
    setError("");
    setCalibrating(true);
    try {
      await saveRegions(project.project_id, regions);
      const res = await measureProject(project.project_id, calibPoints[0], calibPoints[1], refFt);
      onCalibrated(res.feet_per_pixel, res.regions || []);
      setInfoMsg(`Scale calibrated: 1 px ≈ ${res.feet_per_pixel.toFixed(4)} ft. ${res.warning}`);
      setMode("polygon");
      setCalibPoints([]);
    } catch (err) {
      setError(err.message || "Calibration failed.");
    } finally {
      setCalibrating(false);
    }
  }

  async function handleSuggestRegions() {
    setError("");
    setInfoMsg("");
    setSuggesting(true);
    try {
      const res = await suggestRegions(project.project_id);
      const proposed = res.regions || [];
      if (proposed.length > 0) {
        onRegionsChange([...regions, ...proposed]);
        setSelectedId(proposed[0].region_id);
        setInfoMsg("Suggestions are approximate. Review and correct them.");
      }
    } catch (err) {
      setError(err.message || "Failed to suggest regions.");
    } finally {
      setSuggesting(false);
    }
  }

  function acceptAllSuggestions() {
    onRegionsChange(regions.map((r) => ({ ...r, suggested: false })));
    setInfoMsg("All suggested regions accepted.");
  }

  function finishPolygon() {
    if (draftPoints.length < 3) {
      setError("A polygon needs at least 3 points.");
      return;
    }
    setError("");
    const nextIdx = regions.length + 1;
    const regionId = `region-${Date.now().toString(36)}`;
    const name = newName.trim() || `${newCategory.charAt(0).toUpperCase() + newCategory.slice(1)} ${nextIdx}`;
    const newReg = {
      region_id: regionId,
      name,
      category: newCategory,
      polygon: draftPoints,
      material_id: null,
      color: null,
      texture: null,
      visible: true,
      suggested: false,
    };
    onRegionsChange([...regions, newReg]);
    setSelectedId(regionId);
    setDraftPoints([]);
    setNewName("");
  }

  function deleteRegion(regionId) {
    onRegionsChange(regions.filter((r) => r.region_id !== regionId));
    if (selectedId === regionId) setSelectedId(null);
  }

  function updateRegion(regionId, patch) {
    onRegionsChange(regions.map((r) => (r.region_id === regionId ? { ...r, ...patch } : r)));
  }

  async function handleSaveAndContinue() {
    if (regions.length === 0) {
      setError("Please draw or suggest at least one surface region before continuing.");
      return;
    }
    setError("");
    setSaving(true);
    try {
      await saveRegions(project.project_id, regions);
      onNext();
    } catch (err) {
      setError(err.message || "Failed to save regions.");
    } finally {
      setSaving(false);
    }
  }

  const hasSuggested = regions.some((r) => r.suggested);

  return (
    <div style={{ display: "grid", gridTemplateColumns: "340px 1fr", gap: "1rem", alignItems: "start" }}>
      <div className="card">
        <h3>Surface Regions</h3>

        <div style={{ display: "flex", gap: "0.4rem", marginBottom: "0.75rem", flexWrap: "wrap" }}>
          <button className={`btn ${mode === "polygon" ? "btn-primary" : ""}`} onClick={() => setMode("polygon")}>
            Draw Polygon
          </button>
          <button
            className={`btn ${mode === "calibrate" ? "btn-secondary" : ""}`}
            onClick={() => {
              setMode("calibrate");
              setCalibPoints([]);
            }}
          >
            Calibrate Scale
          </button>
          <button className="btn" onClick={handleSuggestRegions} disabled={suggesting}>
            {suggesting ? "Suggesting..." : "Suggest Regions"}
          </button>
        </div>

        {hasSuggested && (
          <div style={{ marginBottom: "0.65rem" }}>
            <button className="btn btn-secondary" style={{ width: "100%", fontSize: "0.82rem" }} onClick={acceptAllSuggestions}>
              Accept All Suggestions
            </button>
          </div>
        )}

        {mode === "calibrate" ? (
          <div style={{ padding: "0.6rem", background: "var(--surface-alt)", borderRadius: "6px", marginBottom: "0.75rem" }}>
            <div style={{ fontWeight: 600, fontSize: "0.85rem", marginBottom: "0.35rem" }}>
              Scale Calibration (Approximate)
            </div>
            <p className="muted" style={{ margin: "0 0 0.5rem", fontSize: "0.78rem" }}>
              Click 2 points on a known reference (default: 7 ft door height).
            </p>
            <div className="form-group" style={{ marginBottom: "0.5rem" }}>
              <label htmlFor="calib-ft">Reference Length (ft)</label>
              <input
                id="calib-ft"
                type="number"
                min="0.5"
                step="0.5"
                value={calibRefFt}
                onChange={(e) => setCalibRefFt(e.target.value)}
              />
            </div>
            <button
              className="btn btn-primary"
              onClick={applyCalibration}
              disabled={calibPoints.length !== 2 || calibrating}
            >
              {calibrating ? "Calibrating..." : `Apply Calibration (${calibPoints.length}/2 pts)`}
            </button>
          </div>
        ) : (
          <>
            <div className="form-group">
              <label htmlFor="region-cat">New Region Category</label>
              <select id="region-cat" value={newCategory} onChange={(e) => setNewCategory(e.target.value)}>
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c.charAt(0).toUpperCase() + c.slice(1)}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="region-name">New Region Label (optional)</label>
              <input
                id="region-name"
                type="text"
                placeholder="e.g., Front Wall"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
              />
            </div>
            <div style={{ display: "flex", gap: "0.5rem", marginBottom: "0.75rem", flexWrap: "wrap" }}>
              <button className="btn btn-primary" onClick={finishPolygon} disabled={draftPoints.length < 3}>
                Finish Polygon ({draftPoints.length} pts)
              </button>
              <button className="btn" onClick={() => setDraftPoints([])} disabled={draftPoints.length === 0}>
                Cancel
              </button>
            </div>
          </>
        )}

        {feetPerPixel && (
          <div className="muted" style={{ fontSize: "0.78rem", marginBottom: "0.5rem" }}>
            Calibrated: 1 px ≈ {feetPerPixel.toFixed(4)} ft
          </div>
        )}

        {error && <div className="alert alert-error">{error}</div>}
        {infoMsg && <div className="alert">{infoMsg}</div>}

        <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem", maxHeight: "260px", overflowY: "auto" }}>
          {regions.map((r) => (
            <div
              key={r.region_id}
              onClick={() => setSelectedId(r.region_id)}
              style={{
                padding: "0.55rem",
                border: `1px solid ${r.region_id === selectedId ? "var(--primary)" : "var(--border)"}`,
                borderLeft: `4px solid ${CAT_COLORS[r.category] || "#2c5f8a"}`,
                borderRadius: "6px",
                background: r.region_id === selectedId ? "#e9f6f0" : "#fff",
                cursor: "pointer",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.35rem" }}>
                <input
                  type="text"
                  value={r.name}
                  onChange={(e) => updateRegion(r.region_id, { name: e.target.value })}
                  style={{ fontWeight: 600, fontSize: "0.84rem", width: "140px", padding: "0.2rem 0.4rem" }}
                />
                <div style={{ display: "flex", gap: "0.25rem" }}>
                  {r.suggested && (
                    <button
                      className="btn btn-primary"
                      style={{ padding: "0.2rem 0.4rem", fontSize: "0.72rem" }}
                      onClick={(e) => {
                        e.stopPropagation();
                        updateRegion(r.region_id, { suggested: false });
                      }}
                    >
                      Accept
                    </button>
                  )}
                  <button
                    className="btn btn-danger"
                    style={{ padding: "0.2rem 0.45rem", fontSize: "0.72rem" }}
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteRegion(r.region_id);
                    }}
                  >
                    Delete
                  </button>
                </div>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginTop: "0.35rem", fontSize: "0.76rem" }}>
                <span className="muted">
                  {r.category} • {r.polygon.length} pts
                  {r.suggested ? ` • ${r.confidence || "low"} conf.` : ""}
                </span>
                <label style={{ display: "flex", alignItems: "center", gap: "0.25rem" }}>
                  <input
                    type="checkbox"
                    checked={r.visible}
                    onChange={(e) => updateRegion(r.region_id, { visible: e.target.checked })}
                  />
                  Visible
                </label>
              </div>
            </div>
          ))}
        </div>

        <div style={{ marginTop: "1rem" }}>
          <button className="btn btn-primary" style={{ width: "100%" }} onClick={handleSaveAndContinue} disabled={saving}>
            {saving ? "Saving Masks..." : "Save Regions & Continue →"}
          </button>
        </div>
      </div>

      <div className="card" style={{ overflow: "auto" }}>
        <canvas
          ref={canvasRef}
          onClick={handleCanvasClick}
          style={{
            width: "100%",
            height: "auto",
            maxHeight: "680px",
            objectFit: "contain",
            cursor: "crosshair",
            borderRadius: "6px",
            border: "1px solid var(--border)",
          }}
        />
      </div>
    </div>
  );
}
