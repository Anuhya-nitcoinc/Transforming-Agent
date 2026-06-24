import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Download, FileCheck2, Play, RotateCcw, Save, XCircle, Zap } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { FileUpload } from "../components/FileUpload";
import { ProgressSteps, ProgressState } from "../components/ProgressSteps";
import { useExecutionPolling } from "../hooks/usePolling";
import { useToast } from "../hooks/useToast";
import { detectPreview, uploadSourceFile } from "../api/upload";
import { useExecutionContext } from "../context/ExecutionContext";

const standardFields = [
  "BARCODE", "BARCODE_TYPE", "SENDER", "REASON_ID", "REASON_NOTE", "DELIVERYNOTE", "REPORTER_PHONE",
  "ENTERED_DATE", "REPORTER_FIRSTNAME", "REPORTER_LASTNAME", "REPORTER_EMAIL", "DUE_DATE", "FLAG",
];

const STORAGE_KEYS = {
  executionId: "upload_execution_id",
  fileName: "upload_file_name",
  status: "upload_status",
  step: "upload_step",
  detectedFormat: "upload_detected_format",
};

const TERMINAL_STATUSES = ["completed", "delivered", "failed", "validation_failed", "delivery_failed"];
const SUCCESS_STATUSES = ["completed", "delivered"];
const STEPS = [
  { id: 1, label: "File Uploaded", statuses: ["pending"] },
  { id: 2, label: "Format Detected", statuses: ["detecting", "detected"] },
  { id: 3, label: "AI Mapping", statuses: ["mapping", "mapped"] },
  { id: 4, label: "Transforming", statuses: ["transforming", "transformed"] },
  { id: 5, label: "Output Ready", statuses: ["delivering", "completed", "delivered"] },
];

function ext(file?: File) {
  return file?.name.split(".").pop()?.toLowerCase() || "";
}

function formatFromExt(value: string) {
  if (value === "dat") return "ptc_db";
  if (value === "edi") return "edi";
  if (value === "db") return "sqlite";
  return value || "unknown";
}

function getStepState(step: typeof STEPS[0], currentStatus?: string): ProgressState {
  if (!currentStatus) return step.id === 1 ? "active" : "pending";
  if (currentStatus === "manual_review") return step.id < 3 ? "done" : step.id === 3 ? "warning" : "pending";
  if (["failed", "validation_failed", "delivery_failed"].includes(currentStatus)) {
    const allStatuses = STEPS.flatMap((item) => item.statuses);
    const failedIndex = Math.max(allStatuses.indexOf(sessionStorage.getItem(STORAGE_KEYS.status) || ""), 0);
    const stepIndex = allStatuses.indexOf(step.statuses[0]);
    return stepIndex < failedIndex ? "done" : stepIndex === failedIndex ? "error" : "pending";
  }
  const allStatuses = STEPS.flatMap((item) => item.statuses);
  const currentIndex = allStatuses.indexOf(currentStatus);
  const stepFirstIndex = allStatuses.indexOf(step.statuses[0]);
  if (step.statuses.includes(currentStatus)) return SUCCESS_STATUSES.includes(currentStatus) && step.id === 5 ? "done" : "active";
  if (currentIndex >= 0 && stepFirstIndex < currentIndex) return "done";
  return "pending";
}

function CompletionCard({
  executionId,
  fileName,
  status,
  onNewUpload,
}: {
  executionId: string;
  fileName?: string;
  status: string;
  onNewUpload: () => void;
}) {
  const navigate = useNavigate();
  const isSuccess = SUCCESS_STATUSES.includes(status);
  const isReview = status === "manual_review";
  const isFailed = ["failed", "validation_failed", "delivery_failed"].includes(status);

  return (
    <div className="card p-8 text-center">
      {isSuccess && (
        <>
          <CheckCircle2 className="mx-auto text-success" size={56} />
          <h2 className="mt-4 text-2xl font-black">Transformation Complete</h2>
          <p className="mt-2 text-muted">{fileName || "Source file"} processed successfully.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <a className="btn-primary inline-flex items-center gap-2" href={`http://127.0.0.1:8000/api/v1/output/${executionId}/download`}>
              <Download size={18} />Download Output File
            </a>
            <button className="btn-ghost" onClick={() => navigate("/executions")}>View Details</button>
            <button className="btn-ghost inline-flex items-center gap-2" onClick={onNewUpload}><RotateCcw size={18} />Upload Another File</button>
          </div>
        </>
      )}
      {isReview && (
        <>
          <AlertTriangle className="mx-auto text-warning" size={56} />
          <h2 className="mt-4 text-2xl font-black">Review Required</h2>
          <p className="mt-2 text-muted">Some field mappings need manual approval before transformation can complete.</p>
          <button className="btn-primary mt-6" onClick={() => navigate("/review")}>Go to Review Page</button>
        </>
      )}
      {isFailed && (
        <>
          <XCircle className="mx-auto text-danger" size={56} />
          <h2 className="mt-4 text-2xl font-black">Transformation Failed</h2>
          <p className="mt-2 text-muted">Something went wrong. Check the execution logs for details.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <button className="btn-primary" onClick={() => navigate("/executions")}>View Error Details</button>
            <button className="btn-ghost inline-flex items-center gap-2" onClick={onNewUpload}><RotateCcw size={18} />Try Again</button>
          </div>
        </>
      )}
    </div>
  );
}

export default function Upload() {
  const { showToast } = useToast();
  const executionContext = useExecutionContext();
  const [step, setStep] = useState(() => Number(sessionStorage.getItem(STORAGE_KEYS.step) || 1));
  const [file, setFile] = useState<File | undefined>();
  const [fileName, setFileName] = useState(() => sessionStorage.getItem(STORAGE_KEYS.fileName) || "");
  const [currentStatus, setCurrentStatus] = useState(() => sessionStorage.getItem(STORAGE_KEYS.status) || "");
  const [targetMode, setTargetMode] = useState<"schema" | "sample" | "format">("schema");
  const [targetFields, setTargetFields] = useState(standardFields);
  const [targetFormat, setTargetFormat] = useState("csv");
  const [outputName, setOutputName] = useState("");
  const [executionId, setExecutionId] = useState<string | undefined>(() => sessionStorage.getItem(STORAGE_KEYS.executionId) || undefined);
  const [preview, setPreview] = useState<any>();
  const [savedDetectedFormat, setSavedDetectedFormat] = useState(() => sessionStorage.getItem(STORAGE_KEYS.detectedFormat) || "");
  const status = useExecutionPolling(executionId);
  const detectedFormat = status.data?.format_type || preview?.format_type || savedDetectedFormat || formatFromExt(ext(file));
  const schemaFields = status.data?.schema?.fields?.length || 0;
  const recordCount = status.data?.schema?.total_rows || "estimating";
  const displayFileName = file?.name || fileName || status.data?.file_name;
  const isTerminal = currentStatus && (TERMINAL_STATUSES.includes(currentStatus) || currentStatus === "manual_review");

  useEffect(() => {
    const savedId = sessionStorage.getItem(STORAGE_KEYS.executionId);
    const savedName = sessionStorage.getItem(STORAGE_KEYS.fileName);
    const savedStatus = sessionStorage.getItem(STORAGE_KEYS.status);
    if (savedId) setExecutionId(savedId);
    if (savedName) setFileName(savedName);
    if (savedStatus) {
      setCurrentStatus(savedStatus);
      setStep(TERMINAL_STATUSES.includes(savedStatus) || savedStatus === "manual_review" ? 3 : Number(sessionStorage.getItem(STORAGE_KEYS.step) || 3));
    }
  }, []);

  useEffect(() => {
    const nextStatus = status.data?.status;
    if (!nextStatus || !executionId) return;
    setCurrentStatus(nextStatus);
    sessionStorage.setItem(STORAGE_KEYS.executionId, executionId);
    sessionStorage.setItem(STORAGE_KEYS.status, nextStatus);
    sessionStorage.setItem(STORAGE_KEYS.step, String(step));
    if (displayFileName) sessionStorage.setItem(STORAGE_KEYS.fileName, displayFileName);
    if (detectedFormat) sessionStorage.setItem(STORAGE_KEYS.detectedFormat, detectedFormat);

    if (TERMINAL_STATUSES.includes(nextStatus)) {
      setStep(3);
      executionContext.clearActiveExecution();
    } else {
      executionContext.setActiveExecution({ activeExecutionId: executionId, fileName: displayFileName, status: nextStatus });
    }
  }, [detectedFormat, displayFileName, executionContext, executionId, status.data?.status, step]);

  useEffect(() => {
    const state = status.data?.status;
    if (state === "manual_review") showToast("Mappings need review", "warning");
    if (state === "completed" || state === "delivered") showToast("Transformation complete - ready to download", "success");
    if (["failed", "validation_failed", "delivery_failed"].includes(state || "")) showToast("Transformation failed", "error");
  }, [status.data?.status, showToast]);

  const progress = useMemo(() => {
    const steps = STEPS.map((item) => ({ label: item.label, state: getStepState(item, currentStatus) }));
    if (currentStatus === "manual_review") steps[2] = { label: "Waiting for mapping approval", state: "warning" };
    if (["failed", "validation_failed", "delivery_failed"].includes(currentStatus)) {
      const failedIndex = steps.findIndex((item) => item.state === "active");
      steps[Math.max(failedIndex, 0)] = { label: "Processing failed", state: "error" };
    }
    return steps;
  }, [currentStatus]);

  function handleFile(nextFile: File) {
    setFile(nextFile);
    setFileName(nextFile.name);
    sessionStorage.setItem(STORAGE_KEYS.fileName, nextFile.name);
    sessionStorage.setItem(STORAGE_KEYS.detectedFormat, formatFromExt(ext(nextFile)));
  }

  async function detectFormat() {
    if (!file) return;
    const response = await detectPreview(file);
    setPreview(response);
    setSavedDetectedFormat(response.format_type || "");
    sessionStorage.setItem(STORAGE_KEYS.detectedFormat, response.format_type || "");
    setStep(2);
    sessionStorage.setItem(STORAGE_KEYS.step, "2");
    showToast("Format detected - no processing started yet", "success");
  }

  async function transformNow() {
    let nextExecutionId = executionId;
    if (!nextExecutionId && file) {
      const response = await uploadSourceFile(file);
      nextExecutionId = String(response.execution_id || "");
      if (!nextExecutionId) throw new Error("Upload response did not include an execution ID");
      setExecutionId(nextExecutionId);
      setFileName(file.name);
      setCurrentStatus("pending");
      sessionStorage.setItem(STORAGE_KEYS.executionId, nextExecutionId);
      sessionStorage.setItem(STORAGE_KEYS.fileName, file.name);
      sessionStorage.setItem(STORAGE_KEYS.status, "pending");
      executionContext.setActiveExecution({ activeExecutionId: nextExecutionId, fileName: file.name, status: "pending" });
      showToast("File uploaded - processing started", "success");
    }
    setStep(3);
    sessionStorage.setItem(STORAGE_KEYS.step, "3");
    showToast("Pipeline started", "info");
  }

  function loadTargetSample(sample: File) {
    const reader = new FileReader();
    reader.onload = () => {
      const firstLine = String(reader.result || "").split(/\r?\n/)[0];
      setTargetFields(firstLine.split(",").filter(Boolean));
      showToast("Target sample schema detected", "success");
    };
    reader.readAsText(sample);
  }

  function handleNewUpload() {
    Object.values(STORAGE_KEYS).forEach((key) => sessionStorage.removeItem(key));
    executionContext.clearActiveExecution();
    setStep(1);
    setFile(undefined);
    setFileName("");
    setCurrentStatus("");
    setTargetMode("schema");
    setTargetFields(standardFields);
    setTargetFormat("csv");
    setOutputName("");
    setExecutionId(undefined);
    setPreview(undefined);
    setSavedDetectedFormat("");
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <div className="flex items-center gap-3 text-accent"><Zap /><span className="font-bold">Primary Workflow</span></div>
        <h1 className="mt-2 text-3xl font-black">Upload and Transform</h1>
        <p className="mt-2 text-muted">Upload a source file, choose the target schema, and watch the pipeline complete in real time.</p>
      </div>

      <div className="grid grid-cols-3 gap-3">
        {["Upload Source", "Configure Target", "Review and Transform"].map((label, index) => (
          <div key={label} className={`card p-4 ${step === index + 1 ? "border-accent" : ""}`}><div className="text-xs text-muted">Step {index + 1}</div><div className="font-bold">{label}</div></div>
        ))}
      </div>

      {step === 1 && (
        <section className="card p-6">
          <FileUpload onFile={handleFile} />
          <div className="mt-4 text-sm text-muted">Supported: PTC_DB (.dat) | CSV | XML | EDI (.edi) | XLSX | JSON | SQLite (.db)</div>
          {file && <div className="mt-5 rounded-xl bg-panel p-4"><b>{file.name}</b><div className="text-sm text-muted">{(file.size / 1024).toFixed(1)} KB - .{ext(file)}</div></div>}
          <button className="btn-primary mt-5" disabled={!file} onClick={detectFormat}>Detect Format</button>
          {preview && <span className="ml-4 rounded-full bg-[#003D35] px-3 py-2 text-sm font-bold text-success">{preview.format_type?.toUpperCase()} detected</span>}
        </section>
      )}

      {step === 2 && (
        <section className="grid grid-cols-[1fr_360px] gap-6">
          <div className="card space-y-5 p-6">
            <h2 className="text-xl font-bold">Configure Target</h2>
            <div className="grid gap-3">
              <label className="flex gap-3"><input type="radio" checked={targetMode === "schema"} onChange={() => { setTargetMode("schema"); setTargetFields(standardFields); }} />Use existing target schema</label>
              <select className="input-dark" disabled={targetMode !== "schema"}><option>standard_output_csv (13 fields: BARCODE, BARCODE_TYPE...)</option></select>
              <label className="flex gap-3"><input type="radio" checked={targetMode === "sample"} onChange={() => setTargetMode("sample")} />Upload target sample file</label>
              <FileUpload compact onFile={loadTargetSample} />
              <label className="flex gap-3"><input type="radio" checked={targetMode === "format"} onChange={() => setTargetMode("format")} />Define target format only</label>
              <select className="input-dark" value={targetFormat} onChange={(event) => setTargetFormat(event.target.value)}><option>csv</option><option>json</option><option>xml</option><option>xlsx</option></select>
              {targetFormat === "csv" && <input className="input-dark" placeholder="Delimiter: ," defaultValue="," />}
              <input className="input-dark" value={outputName} onChange={(event) => setOutputName(event.target.value)} placeholder="Output file name (optional)" />
            </div>
          </div>
          <div className="card p-5">
            <h3 className="font-bold">Target Fields</h3>
            <div className="mt-4 flex flex-wrap gap-2">{targetFields.map((field) => <span key={field} className="rounded-full bg-panel px-3 py-1 text-xs text-muted">{field}</span>)}</div>
            <button className="btn-primary mt-6 w-full" onClick={() => { setStep(3); sessionStorage.setItem(STORAGE_KEYS.step, "3"); }}>Continue</button>
          </div>
        </section>
      )}

      {step === 3 && (
        <section className="grid grid-cols-[1fr_420px] gap-6">
          <div className="space-y-6">
            {isTerminal && executionId ? (
              <CompletionCard executionId={executionId} fileName={displayFileName} status={currentStatus} onNewUpload={handleNewUpload} />
            ) : (
              <div className="card p-6">
                <h2 className="text-xl font-bold">Review</h2>
                <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
                  <div className="rounded-xl bg-panel p-4"><div className="text-muted">Source</div><b>{displayFileName}</b><p>{detectedFormat} - {recordCount} records</p></div>
                  <div className="rounded-xl bg-panel p-4"><div className="text-muted">Target</div><b>standard_output_csv</b><p>{targetFormat.toUpperCase()} - {targetFields.length} fields</p></div>
                  <div className="rounded-xl bg-panel p-4"><div className="text-muted">Mappings</div><b>13 auto-approved</b><p>0 need review after cleanup</p></div>
                  <div className="rounded-xl bg-panel p-4"><div className="text-muted">Output</div><b>{outputName || "source_timestamp.csv"}</b></div>
                </div>
                <div className="mt-6 flex gap-3">
                  <button className="btn-primary flex items-center gap-2" onClick={transformNow}><Play size={18} />Transform Now</button>
                  <button className="btn-ghost flex items-center gap-2"><Save size={18} />Save as Integration</button>
                </div>
              </div>
            )}
          </div>
          <ProgressSteps steps={progress} />
        </section>
      )}

      {executionId && <div className="card flex items-center gap-3 p-4 text-sm text-muted"><FileCheck2 className="text-success" />Execution ID: {executionId}</div>}
    </div>
  );
}
