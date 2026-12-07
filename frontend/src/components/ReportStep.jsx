import { useState } from "react";
import { generateReport, resolveStorageUrl } from "../services/api";

export default function ReportStep({ project, estimate, designs = [], selectedDesignId }) {
  const [reportUrl, setReportUrl] = useState(project?.report_url || "");
  const [chosenDesignId, setChosenDesignId] = useState(selectedDesignId || designs[0]?.design_id || "");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const chosenDesign = designs.find((d) => d.design_id === chosenDesignId);
  const hasDesignPreview = Boolean(
    chosenDesign?.preview_url ||
      chosenDesign?.preview_path ||
      project?.preview_url ||
      project?.preview_path,
  );
  const missingPreviewMessage =
    "Redesigned preview not generated yet. Generate a preview in Step 4 and download the report again.";

  async function handleGeneratePdf() {
    setError("");
    setLoading(true);
    try {
      const res = await generateReport(project.project_id, chosenDesignId || null);
      setReportUrl(`${res.report_url}?t=${Date.now()}`);
    } catch (err) {
      setError(err.message || "Failed to generate PDF report.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card">
      <h3>PDF Renovation & Cost Report</h3>
      <p className="muted">
        Generate a downloadable PDF containing the original house photo, selected design preview, region measurements,
        itemized quantities, category totals, and planning limitations.
      </p>

      {!estimate && (
        <div className="alert">
          Tip: Calculate an estimate in Step 5 first so your PDF includes the full itemized cost table.
        </div>
      )}

      {!hasDesignPreview && (
        <div className="alert" id="report-preview-warning">
          {missingPreviewMessage}
        </div>
      )}

      {designs.length > 0 && (
        <div className="form-group" style={{ maxWidth: "320px", marginTop: "0.75rem" }}>
          <label htmlFor="report-design-select">Design Variant for Report</label>
          <select
            id="report-design-select"
            value={chosenDesignId}
            onChange={(e) => setChosenDesignId(e.target.value)}
          >
            {designs.map((d) => (
              <option key={d.design_id} value={d.design_id}>
                {d.name}
              </option>
            ))}
          </select>
        </div>
      )}

      {error && <div className="alert alert-error">{error}</div>}

      <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", flexWrap: "wrap", marginTop: "1rem" }}>
        <button className="btn btn-primary" onClick={handleGeneratePdf} disabled={loading}>
          {loading ? "Generating PDF..." : "Generate PDF Report"}
        </button>

        {reportUrl && (
          <a
            href={resolveStorageUrl(reportUrl)}
            target="_blank"
            rel="noopener noreferrer"
            download
            className="btn btn-secondary"
            style={{ textDecoration: "none", display: "inline-block" }}
            title={!hasDesignPreview ? missingPreviewMessage : undefined}
            aria-describedby={!hasDesignPreview ? "report-preview-warning" : undefined}
          >
            Download PDF Report
          </a>
        )}
      </div>
    </div>
  );
}
