import { useEffect, useState } from "react";
import { calculateEstimate, deductOpenings } from "../services/api";

export default function EstimateStep({
  project,
  regions,
  materials,
  feetPerPixel,
  calibratedRegions = [],
  initialOverrides = {},
  estimate,
  onEstimateCalculated,
  onNext,
}) {
  const [measurements, setMeasurements] = useState({});
  const [overrides, setOverrides] = useState(initialOverrides || {});
  const [taxPercent, setTaxPercent] = useState(0);
  const [otherCosts, setOtherCosts] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setOverrides(initialOverrides || {});
  }, [project?.project_id]);

  useEffect(() => {
    const init = {};
    const calibMap = Object.fromEntries((calibratedRegions || []).map((c) => [c.region_id, c]));
    regions.forEach((r) => {
      const mat = materials.find((m) => m.material_id === r.material_id);
      const isRailing = mat?.measurement_mode === "length";
      const calib = calibMap[r.region_id];
      const existing = measurements[r.region_id];

      init[r.region_id] = existing || {
        measurement_type: isRailing ? "length" : "area",
        measurement_source: calib ? "calibrated-estimate" : "user-entered",
        width_ft: isRailing ? "" : String(calib ? calib.width_ft : 20),
        height_ft: isRailing ? "" : String(calib ? calib.height_ft : 12),
        opening_area_sqft: isRailing ? "0" : "32",
        direct_area_sqft: "",
        length_ft: isRailing ? String(calib ? calib.width_ft : 20) : "",
        coats: mat?.default_coats || 2,
      };
    });
    setMeasurements(init);
  }, [regions, materials, calibratedRegions]);

  async function handleDeductDetectedOpenings() {
    setError("");
    try {
      const res = await deductOpenings(project.project_id);
      const deds = res.deductions || {};
      setMeasurements((prev) => {
        const next = { ...prev };
        Object.entries(deds).forEach(([rid, sqft]) => {
          if (next[rid]) {
            next[rid] = { ...next[rid], opening_area_sqft: String(sqft) };
          }
        });
        return next;
      });
    } catch (err) {
      setError(err.message || "Could not deduct detected openings.");
    }
  }

  function updateMeasure(regionId, field, value) {
    setMeasurements((prev) => ({
      ...prev,
      [regionId]: { ...prev[regionId], [field]: value },
    }));
  }

  function addOpeningPreset(regionId, sqft) {
    const cur = Number(measurements[regionId]?.opening_area_sqft || 0);
    updateMeasure(regionId, "opening_area_sqft", String(cur + sqft));
  }

  function updateOverride(materialId, field, value) {
    setOverrides((prev) => ({
      ...prev,
      [materialId]: {
        ...(prev[materialId] || {}),
        [field]: value === "" ? undefined : Number(value),
      },
    }));
  }

  async function runEstimate() {
    setError("");
    setLoading(true);
    try {
      const payloadRegions = regions
        .filter((r) => r.material_id)
        .map((r) => {
          const m = measurements[r.region_id] || {};
          return {
            region_id: r.region_id,
            region_name: r.name,
            material_id: r.material_id,
            measurement_type: m.measurement_type || "area",
            measurement_source: m.measurement_source || "user-entered",
            width_ft: m.width_ft !== "" ? Number(m.width_ft) : null,
            height_ft: m.height_ft !== "" ? Number(m.height_ft) : null,
            opening_area_sqft: m.opening_area_sqft !== "" ? Number(m.opening_area_sqft) : 0,
            direct_area_sqft: m.direct_area_sqft !== "" ? Number(m.direct_area_sqft) : null,
            length_ft: m.length_ft !== "" ? Number(m.length_ft) : null,
            coats: Number(m.coats || 1),
          };
        });

      const res = await calculateEstimate(project.project_id, {
        regions: payloadRegions,
        overrides,
        tax_percent: Number(taxPercent || 0),
        other_costs: Number(otherCosts || 0),
      });
      onEstimateCalculated(res);
    } catch (err) {
      setError(err.message || "Estimation failed.");
    } finally {
      setLoading(false);
    }
  }

  const usedMaterials = Array.from(new Set(regions.map((r) => r.material_id).filter(Boolean)))
    .map((id) => materials.find((m) => m.material_id === id))
    .filter(Boolean);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      <div className="card">
        <h3>1. Surface Measurements</h3>
        {feetPerPixel ? (
          <div className="alert" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
            <div>
              <strong>Calibrated Estimate Active:</strong> Dimensions are prefilled from your scale calibration (1 px ≈{" "}
              {feetPerPixel.toFixed(4)} ft). Perspective distortion makes single-photo calibration approximate (roughly
              ±15–25% for a frontal photo).
            </div>
            <button type="button" className="btn" onClick={handleDeductDetectedOpenings}>
              Deduct Detected Openings
            </button>
          </div>
        ) : (
          <p className="muted">
            Enter real-world dimensions in feet, or use Calibrate Scale in Step 2 for an approximate prefill.
          </p>
        )}

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Region</th>
                <th>Material</th>
                <th>Mode</th>
                <th>Dimensions / Area / Length</th>
                <th>Openings (sq.ft.)</th>
                <th>Coats</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {regions.map((r) => {
                const mat = materials.find((m) => m.material_id === r.material_id);
                const m = measurements[r.region_id] || {};
                const isLength = mat?.measurement_mode === "length" || m.measurement_type === "length";
                return (
                  <tr key={r.region_id}>
                    <td style={{ fontWeight: 600 }}>{r.name}</td>
                    <td>{mat?.name || "Unassigned"}</td>
                    <td>
                      <select
                        value={m.measurement_type || "area"}
                        onChange={(e) => updateMeasure(r.region_id, "measurement_type", e.target.value)}
                        disabled={mat?.measurement_mode === "length"}
                      >
                        <option value="area">Width × Height</option>
                        <option value="direct_area">Direct Area</option>
                        {mat?.measurement_mode === "length" && <option value="length">Running Length</option>}
                      </select>
                    </td>
                    <td>
                      {isLength ? (
                        <input
                          type="number"
                          min="0"
                          step="0.1"
                          placeholder="Length (ft)"
                          value={m.length_ft ?? ""}
                          onChange={(e) => updateMeasure(r.region_id, "length_ft", e.target.value)}
                          style={{ width: "110px" }}
                        />
                      ) : m.measurement_type === "direct_area" ? (
                        <input
                          type="number"
                          min="0"
                          step="0.1"
                          placeholder="Area (sq.ft.)"
                          value={m.direct_area_sqft ?? ""}
                          onChange={(e) => updateMeasure(r.region_id, "direct_area_sqft", e.target.value)}
                          style={{ width: "120px" }}
                        />
                      ) : (
                        <div style={{ display: "flex", gap: "0.35rem", alignItems: "center" }}>
                          <input
                            type="number"
                            min="0"
                            step="0.1"
                            placeholder="W (ft)"
                            value={m.width_ft ?? ""}
                            onChange={(e) => updateMeasure(r.region_id, "width_ft", e.target.value)}
                            style={{ width: "75px" }}
                          />
                          <span>×</span>
                          <input
                            type="number"
                            min="0"
                            step="0.1"
                            placeholder="H (ft)"
                            value={m.height_ft ?? ""}
                            onChange={(e) => updateMeasure(r.region_id, "height_ft", e.target.value)}
                            style={{ width: "75px" }}
                          />
                        </div>
                      )}
                    </td>
                    <td>
                      {!isLength ? (
                        <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                          <input
                            type="number"
                            min="0"
                            step="0.1"
                            value={m.opening_area_sqft ?? "0"}
                            onChange={(e) => updateMeasure(r.region_id, "opening_area_sqft", e.target.value)}
                            style={{ width: "85px" }}
                          />
                          <div style={{ display: "flex", gap: "0.25rem" }}>
                            <button
                              type="button"
                              className="btn"
                              style={{ padding: "0.1rem 0.35rem", fontSize: "0.7rem" }}
                              onClick={() => addOpeningPreset(r.region_id, 21)}
                            >
                              +Door (21)
                            </button>
                            <button
                              type="button"
                              className="btn"
                              style={{ padding: "0.1rem 0.35rem", fontSize: "0.7rem" }}
                              onClick={() => addOpeningPreset(r.region_id, 16)}
                            >
                              +Win (16)
                            </button>
                          </div>
                        </div>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      {mat?.supports_coats ? (
                        <input
                          type="number"
                          min="1"
                          max="10"
                          value={m.coats ?? 2}
                          onChange={(e) => updateMeasure(r.region_id, "coats", e.target.value)}
                          style={{ width: "60px" }}
                        />
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      <select
                        value={m.measurement_source || "user-entered"}
                        onChange={(e) => updateMeasure(r.region_id, "measurement_source", e.target.value)}
                      >
                        <option value="user-entered">User-entered</option>
                        <option value="calibrated-estimate">Calibrated estimate</option>
                        <option value="assumed">Assumed</option>
                      </select>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3>2. Per-Project Rate Overrides & Tax</h3>
        <p className="muted">Changes here apply only to this project and do not modify global catalog defaults.</p>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Material</th>
                <th>Material Rate (₹)</th>
                <th>Coverage (sq.ft./unit)</th>
                <th>Wastage (%)</th>
                <th>Labour Rate (₹)</th>
              </tr>
            </thead>
            <tbody>
              {usedMaterials.map((mat) => {
                const ov = overrides[mat.material_id] || {};
                return (
                  <tr key={mat.material_id}>
                    <td style={{ fontWeight: 600 }}>{mat.name}</td>
                    <td>
                      <input
                        type="number"
                        min="0"
                        value={ov.rate ?? mat.rate}
                        onChange={(e) => updateOverride(mat.material_id, "rate", e.target.value)}
                        style={{ width: "95px" }}
                      />
                    </td>
                    <td>
                      {mat.coverage ? (
                        <input
                          type="number"
                          min="1"
                          value={ov.coverage ?? mat.coverage}
                          onChange={(e) => updateOverride(mat.material_id, "coverage", e.target.value)}
                          style={{ width: "95px" }}
                        />
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      <input
                        type="number"
                        min="0"
                        max="100"
                        value={ov.wastage_percent ?? mat.wastage_percent}
                        onChange={(e) => updateOverride(mat.material_id, "wastage_percent", e.target.value)}
                        style={{ width: "80px" }}
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        min="0"
                        value={ov.labour_rate ?? mat.labour_rate}
                        onChange={(e) => updateOverride(mat.material_id, "labour_rate", e.target.value)}
                        style={{ width: "95px" }}
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <div style={{ display: "flex", gap: "1rem", marginTop: "1rem", flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label htmlFor="tax-pct">Optional Tax / Contingency (%)</label>
            <input
              id="tax-pct"
              type="number"
              min="0"
              max="100"
              value={taxPercent}
              onChange={(e) => setTaxPercent(e.target.value)}
              style={{ width: "140px" }}
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label htmlFor="other-costs">Other Costs (₹)</label>
            <input
              id="other-costs"
              type="number"
              min="0"
              value={otherCosts}
              onChange={(e) => setOtherCosts(e.target.value)}
              style={{ width: "140px" }}
            />
          </div>
          <button className="btn btn-primary" onClick={runEstimate} disabled={loading}>
            {loading ? "Calculating..." : "Calculate / Recalculate Estimate"}
          </button>
        </div>
        {error && <div className="alert alert-error" style={{ marginTop: "0.75rem" }}>{error}</div>}
      </div>

      {estimate && (
        <div className="card">
          <h3>3. Itemized Cost Breakdown</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Region</th>
                  <th>Material</th>
                  <th>Net Measure</th>
                  <th>Formula</th>
                  <th>Qty (Purchase)</th>
                  <th>Material Cost</th>
                  <th>Labour Cost</th>
                  <th>Line Total</th>
                </tr>
              </thead>
              <tbody>
                {estimate.line_items.map((item) => (
                  <tr key={item.region_id}>
                    <td style={{ fontWeight: 600 }}>{item.region_name}</td>
                    <td>{item.material_name}</td>
                    <td>
                      {item.net_measure} {item.measure_unit}
                    </td>
                    <td className="muted" style={{ fontSize: "0.78rem" }}>{item.formula}</td>
                    <td>
                      {item.calculated_quantity} → <strong>{item.purchase_quantity} {item.material_unit}</strong>
                    </td>
                    <td>₹{item.material_cost.toLocaleString("en-IN")}</td>
                    <td>₹{item.labour_cost.toLocaleString("en-IN")}</td>
                    <td style={{ fontWeight: 700 }}>₹{item.line_total.toLocaleString("en-IN")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {estimate.category_totals && Object.keys(estimate.category_totals).length > 0 && (
            <div style={{ marginTop: "1rem" }}>
              <h4 style={{ margin: "0 0 0.5rem" }}>Category Totals</h4>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Category</th>
                      <th>Material Cost</th>
                      <th>Labour Cost</th>
                      <th>Category Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(estimate.category_totals).map(([cat, vals]) => (
                      <tr key={cat}>
                        <td style={{ fontWeight: 600, textTransform: "capitalize" }}>{cat}</td>
                        <td>₹{vals.material_cost.toLocaleString("en-IN")}</td>
                        <td>₹{vals.labour_cost.toLocaleString("en-IN")}</td>
                        <td style={{ fontWeight: 700 }}>₹{vals.total.toLocaleString("en-IN")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div style={{ marginTop: "1rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
            <div className="muted" style={{ maxWidth: "650px", fontSize: "0.8rem" }}>
              {estimate.disclaimer}
            </div>
            <div style={{ textAlign: "right" }}>
              <div>Subtotal: <strong>₹{estimate.subtotal.toLocaleString("en-IN")}</strong></div>
              {estimate.tax_amount > 0 && <div>Tax ({estimate.tax_percent}%): ₹{estimate.tax_amount.toLocaleString("en-IN")}</div>}
              {estimate.other_costs > 0 && <div>Other: ₹{estimate.other_costs.toLocaleString("en-IN")}</div>}
              <div style={{ fontSize: "1.35rem", fontWeight: 700, color: "var(--primary)", marginTop: "0.25rem" }}>
                Grand Total: ₹{estimate.grand_total.toLocaleString("en-IN")}
              </div>
              <button className="btn btn-secondary" style={{ marginTop: "0.5rem" }} onClick={onNext}>
                Continue to PDF Report →
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
