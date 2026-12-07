const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export function getApiBase() {
  return API_BASE;
}

export function resolveStorageUrl(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE}${path.startsWith("/") ? "" : "/"}${path}`;
}

async function handleResponse(res) {
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }
  return res.json();
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/api/health`);
  return handleResponse(res);
}

export async function createProject(file, projectName) {
  const formData = new FormData();
  formData.append("image", file);
  if (projectName) {
    formData.append("project_name", projectName);
  }
  const res = await fetch(`${API_BASE}/api/projects`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function getProject(projectId) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}`);
  return handleResponse(res);
}

export async function listProjects() {
  const res = await fetch(`${API_BASE}/api/projects`);
  return handleResponse(res);
}

export async function saveRegions(projectId, regions) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}/regions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ regions }),
  });
  return handleResponse(res);
}

export async function getMaterials() {
  const res = await fetch(`${API_BASE}/api/materials`);
  return handleResponse(res);
}

export async function updateMaterial(materialId, payload) {
  const res = await fetch(`${API_BASE}/api/materials/${materialId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function suggestRegions(projectId) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}/suggest-regions`, {
    method: "POST",
  });
  return handleResponse(res);
}

export async function measureProject(projectId, point1, point2, realLengthFt) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}/measure`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ point1, point2, real_length_ft: realLengthFt }),
  });
  return handleResponse(res);
}

export async function deductOpenings(projectId) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}/deduct-openings`, {
    method: "POST",
  });
  return handleResponse(res);
}

export async function generatePreview(projectId, regionMaterials, designId = "option-a", designName = "Option A") {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      region_materials: regionMaterials,
      design_id: designId,
      design_name: designName,
    }),
  });
  return handleResponse(res);
}

export async function calculateEstimate(projectId, payload) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}/estimate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function generateReport(projectId, designId = null) {
  const res = await fetch(`${API_BASE}/api/projects/${projectId}/report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ design_id: designId }),
  });
  return handleResponse(res);
}
