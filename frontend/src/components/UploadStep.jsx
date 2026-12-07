import { useRef, useState } from "react";
import { createProject, getProject, resolveStorageUrl } from "../services/api";

export default function UploadStep({ project, recentProjects, onProjectLoaded, onNext }) {
  const [projectName, setProjectName] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef(null);

  async function handleFile(file) {
    if (!file) return;
    setError("");
    const allowed = ["image/jpeg", "image/png", "image/webp"];
    if (!allowed.includes(file.type)) {
      setError(`Unsupported file type (${file.type || "unknown"}). Please upload JPG, PNG, or WebP.`);
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      setError("File exceeds 15 MB limit.");
      return;
    }

    setLoading(true);
    try {
      const created = await createProject(file, projectName.trim() || undefined);
      const detail = await getProject(created.project_id);
      onProjectLoaded(detail);
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSelectRecent(projectId) {
    setError("");
    setLoading(true);
    try {
      const detail = await getProject(projectId);
      onProjectLoaded(detail);
    } catch (err) {
      setError(err.message || "Failed to load project.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid-2">
      <div className="card">
        <h3>Upload House Exterior Photo</h3>
        <p className="muted">Supported formats: JPG, JPEG, PNG, WebP (min 320×240, max 15 MB).</p>

        <div className="form-group">
          <label htmlFor="project-name-input">Project Name (optional)</label>
          <input
            id="project-name-input"
            type="text"
            placeholder="e.g., Front Facade Renovation"
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
          />
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragActive(false);
            if (e.dataTransfer.files?.[0]) handleFile(e.dataTransfer.files[0]);
          }}
          onClick={() => inputRef.current?.click()}
          style={{
            border: `2px dashed ${dragActive ? "var(--primary)" : "var(--border)"}`,
            borderRadius: "var(--radius)",
            padding: "2rem 1rem",
            textAlign: "center",
            background: dragActive ? "#e9f6f0" : "var(--surface-alt)",
            cursor: "pointer",
            marginBottom: "1rem",
          }}
        >
          <input
            ref={inputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            style={{ display: "none" }}
            onChange={(e) => handleFile(e.target.files?.[0])}
          />
          <p style={{ margin: 0, fontWeight: 600 }}>
            {loading ? "Uploading and validating..." : "Drag & drop a house photo here, or click to browse"}
          </p>
          <p className="muted" style={{ margin: "0.35rem 0 0" }}>
            Clear daylight front-facing photos work best.
          </p>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        {project?.quality_warnings?.length > 0 && (
          <div className="alert">
            <strong>Photo Quality Notice:</strong> {project.quality_warnings.join(" ")}
          </div>
        )}

        {project && (
          <div style={{ marginTop: "1rem" }}>
            <p style={{ fontWeight: 600, marginBottom: "0.4rem" }}>
              Loaded: {project.project_name} ({project.image_width} × {project.image_height} px)
            </p>
            <img
              src={resolveStorageUrl(project.image_url)}
              alt={project.project_name}
              style={{ maxWidth: "100%", maxHeight: "260px", borderRadius: "6px", border: "1px solid var(--border)" }}
            />
            <div style={{ marginTop: "0.75rem" }}>
              <button className="btn btn-primary" onClick={onNext}>
                Continue to Mark Surfaces →
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <h3>Recent Projects</h3>
        {recentProjects.length === 0 ? (
          <p className="muted">No saved projects yet. Upload a photo to get started.</p>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {recentProjects.map((p) => (
              <div
                key={p.project_id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "0.6rem 0.75rem",
                  border: "1px solid var(--border)",
                  borderRadius: "6px",
                }}
              >
                <div>
                  <div style={{ fontWeight: 600, fontSize: "0.92rem" }}>{p.project_name}</div>
                  <div className="muted" style={{ fontSize: "0.78rem" }}>
                    {p.image_width} × {p.image_height} px
                  </div>
                </div>
                <button className="btn" onClick={() => handleSelectRecent(p.project_id)} disabled={loading}>
                  Open
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
