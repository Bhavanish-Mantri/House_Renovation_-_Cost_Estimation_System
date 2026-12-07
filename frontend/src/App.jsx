import { useEffect, useState } from "react";
import EstimateStep from "./components/EstimateStep";
import MaterialStep from "./components/MaterialStep";
import PreviewStep from "./components/PreviewStep";
import RegionEditorStep from "./components/RegionEditorStep";
import ReportStep from "./components/ReportStep";
import UploadStep from "./components/UploadStep";
import { checkHealth, getMaterials, listProjects } from "./services/api";

const STEPS = [
  { id: "upload", label: "1. Upload" },
  { id: "regions", label: "2. Mark Surfaces" },
  { id: "materials", label: "3. Choose Materials" },
  { id: "preview", label: "4. Preview" },
  { id: "measurements", label: "5. Measurements & Estimate" },
  { id: "report", label: "6. Report" },
];

export default function App() {
  const [health, setHealth] = useState({ status: "checking", detail: "" });
  const [activeStep, setActiveStep] = useState("upload");
  const [project, setProject] = useState(null);
  const [recentProjects, setRecentProjects] = useState([]);
  const [regions, setRegions] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [designs, setDesigns] = useState([]);
  const [selectedDesignId, setSelectedDesignId] = useState("option-a");
  const [feetPerPixel, setFeetPerPixel] = useState(null);
  const [calibratedRegions, setCalibratedRegions] = useState([]);
  const [estimate, setEstimate] = useState(null);

  useEffect(() => {
    checkHealth()
      .then((res) => setHealth({ status: res.status === "ok" ? "ok" : "err", detail: res.service || "" }))
      .catch((err) => setHealth({ status: "err", detail: err.message }));

    getMaterials()
      .then((res) => setMaterials(res.materials || []))
      .catch(() => {});

    listProjects()
      .then((res) => setRecentProjects(Array.isArray(res) ? res : []))
      .catch(() => {});
  }, []);

  function handleProjectLoaded(detail) {
    setProject(detail);
    setRegions(detail.regions || []);
    setDesigns(detail.designs || []);
    setSelectedDesignId(detail.designs?.[0]?.design_id || "option-a");
    setFeetPerPixel(detail.calibration?.feet_per_pixel || null);
    setEstimate(detail.last_estimate || null);
    listProjects().then((res) => setRecentProjects(Array.isArray(res) ? res : [])).catch(() => {});
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-title">Exterior House Renovation & Cost Estimator</span>
          <span className="brand-sub">
            {project ? `Project: ${project.project_name}` : "Pre-construction planning assistant (approximate estimates)"}
          </span>
        </div>

        <span className={`status-pill ${health.status === "ok" ? "ok" : "err"}`}>
          API: {health.status === "ok" ? "Connected" : health.status === "checking" ? "Checking..." : "Offline"}
        </span>
      </header>

      <div className="stepper" role="tablist" aria-label="Workflow steps">
        {STEPS.map((step) => {
          const disabled = step.id !== "upload" && !project;
          return (
            <button
              key={step.id}
              className={`step-btn ${activeStep === step.id ? "active" : ""}`}
              onClick={() => setActiveStep(step.id)}
              disabled={disabled}
            >
              {step.label}
            </button>
          );
        })}
      </div>

      <main className="main-content">
        {activeStep === "upload" && (
          <UploadStep
            project={project}
            recentProjects={recentProjects}
            onProjectLoaded={handleProjectLoaded}
            onNext={() => setActiveStep("regions")}
          />
        )}

        {activeStep === "regions" && project && (
          <RegionEditorStep
            project={project}
            regions={regions}
            onRegionsChange={setRegions}
            feetPerPixel={feetPerPixel}
            onCalibrated={(fpp, measuredRegs) => {
              setFeetPerPixel(fpp);
              setCalibratedRegions(measuredRegs || []);
            }}
            onNext={() => setActiveStep("materials")}
          />
        )}

        {activeStep === "materials" && project && (
          <MaterialStep
            regions={regions}
            materials={materials}
            onRegionsChange={setRegions}
            onNext={() => setActiveStep("preview")}
          />
        )}

        {activeStep === "preview" && project && (
          <PreviewStep
            project={project}
            regions={regions}
            designs={designs}
            selectedDesignId={selectedDesignId}
            onDesignUpdated={setDesigns}
            onSelectDesign={setSelectedDesignId}
            onNext={() => setActiveStep("measurements")}
          />
        )}

        {activeStep === "measurements" && project && (
          <EstimateStep
            project={project}
            regions={regions}
            materials={materials}
            feetPerPixel={feetPerPixel}
            calibratedRegions={calibratedRegions}
            initialOverrides={project.rate_overrides || {}}
            estimate={estimate}
            onEstimateCalculated={setEstimate}
            onNext={() => setActiveStep("report")}
          />
        )}

        {activeStep === "report" && project && (
          <ReportStep
            project={project}
            estimate={estimate}
            designs={designs}
            selectedDesignId={selectedDesignId}
          />
        )}
      </main>
    </div>
  );
}
