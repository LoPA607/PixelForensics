
"use client";

import { useState } from "react";
import {
  ShieldCheck,
  Upload,
  ScanSearch,
  FileText,
  Settings,
  Image as ImageIcon,
  Layers,
  Copy,
  Activity,
  LoaderCircle,
  AlertCircle,
  Search,
} from "lucide-react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const AGENT_URL =
  process.env.NEXT_PUBLIC_AGENT_URL || "http://localhost:8001";

interface ForensicFinding {
  technique: string;
  level: string;
  observation: string;
}

interface NoiseStatistics {
  mean_residual: number;
  std_residual: number;
  p95_residual: number;
  pixels_above_20_pct: number;
}

interface ForensicSummary {
  status: string;
  overall_assessment: string;
  findings: ForensicFinding[];
  noise_statistics: NoiseStatistics;
  limitations: string[];
}

interface EvidenceRegion {
  x: number;
  y: number;
  width: number;
  height: number;
  area: number;
  center: {
    x: number;
    y: number;
  };
  area_percentage: number;
}


interface AnalysisResponse {
  filename: string;
  dimensions: [number, number];
  ela: string;
  noise: string;
  copy_move: string;
  evidence_overlay: string;
  evidence_regions: EvidenceRegion[];
  evidence_threshold: number;
  metrics: {
    ela_max_difference: number;
    copy_move_matches: number;
    noise_mean_residual: number;
    noise_p95_residual: number;
    noise_pixels_above_20_pct: number;
  };
  forensic_summary: ForensicSummary;
  storage: {
    bucket: string;
    key: string;
    download_url: string;
  };
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [activeTab, setActiveTab] = useState("original");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [agentLoading, setAgentLoading] = useState(false);
  const [aiReport, setAiReport] = useState("");
  const [agentError, setAgentError] = useState("");

  function selectFile(selected?: File) {
    if (!selected) return;

    if (!["image/jpeg", "image/png", "image/webp"].includes(selected.type)) {
      setError("Please upload a JPG, PNG or WebP image.");
      return;
    }

    if (selected.size > 10 * 1024 * 1024) {
      setError("Maximum image size is 10 MB.");
      return;
    }

    setError("");
    setResult(null);
    setFile(selected);

    setPreview((oldPreview) => {
      if (oldPreview) URL.revokeObjectURL(oldPreview);
      return URL.createObjectURL(selected);
    });
  }

  async function analyzeImage() {
    if (!file) return;

    setLoading(true);
    setError("");
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_URL}/analyze`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error(data?.detail || "Analysis failed.");
      }

      const data: AnalysisResponse = await response.json();

      setResult(data);
      setActiveTab("original");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }

  async function downloadReport() {
    if (!file || !result) return;

    try {
      setError("");

      const formData = new FormData();
      formData.append("file", file);
      formData.append("analysis_json", JSON.stringify(result));

      const response = await fetch(`${API_URL}/report`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error(
          data?.detail || "Could not generate PDF report."
        );
      }

      const blob = await response.blob();
      const downloadUrl = URL.createObjectURL(blob);

      const link = document.createElement("a");
      link.href = downloadUrl;
      link.download = `${file.name.replace(/\.[^/.]+$/, "")}_forensic_report.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      URL.revokeObjectURL(downloadUrl);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "PDF download failed."
      );
    }
  }
  async function generateAIInvestigation() {
    if (!result) return;

    setAgentLoading(true);
    setAgentError("");
    setAiReport("");

    try {
      const response = await fetch(`${AGENT_URL}/investigate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          analysis: result,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "AI investigation failed.");
      }

      setAiReport(data.report);
    } catch (err) {
      setAgentError(
        err instanceof Error ? err.message : "AI investigation failed."
      );
    } finally {
      setAgentLoading(false);
    }
  }

  const analysisImages: Record<string, string> = {
    original: preview,
    ela: result ? `data:image/png;base64,${result.ela}` : "",
    noise: result ? `data:image/png;base64,${result.noise}` : "",
    copy_move: result
      ? `data:image/png;base64,${result.copy_move}`
      : "",
    evidence_overlay: result
      ? `data:image/png;base64,${result.evidence_overlay}`
      : "",
  };


  return (
    <main className="flex min-h-screen bg-[#090d17] text-slate-100">

      {/* SIDEBAR */}
      <aside className="hidden md:flex w-[250px] shrink-0 flex-col border-r border-slate-800 bg-[#0d1422] p-6">
        <div className="mb-14 flex items-center gap-3">
          <div className="rounded-xl bg-indigo-500/20 p-3 text-indigo-300">
            <ShieldCheck size={25} />
          </div>
          <div>
            <h2 className="font-bold">PixelForensics</h2>
            <p className="text-[10px] tracking-widest text-slate-500">
              IMAGE INTELLIGENCE
            </p>
          </div>
        </div>

        <p className="mb-4 text-[10px] font-bold tracking-widest text-slate-500">
          WORKSPACE
        </p>

        <nav className="space-y-2 text-sm">
          <a href="#" className="flex items-center gap-3 rounded-lg bg-indigo-500/15 p-3 text-indigo-300">
            <Activity size={18} /> Dashboard
          </a>
          <a href="#analysis" className="flex items-center gap-3 rounded-lg p-3 text-slate-400 hover:bg-slate-800">
            <ScanSearch size={18} /> Image Analysis
          </a>
          <a href="#report" className="flex items-center gap-3 rounded-lg p-3 text-slate-400 hover:bg-slate-800">
            <FileText size={18} /> Forensic Report
          </a>
        </nav>

        <div className="mt-12">
          <p className="mb-4 text-[10px] font-bold tracking-widest text-slate-500">
            SYSTEM
          </p>
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              <span className="text-xs">Analysis engine</span>
            </div>
            <p className="mt-2 text-[11px] text-emerald-400">
              Local backend configured
            </p>
          </div>
        </div>

        <div className="mt-auto space-y-3 pt-8 text-sm text-slate-400">
          <div className="flex items-center gap-3">
            <Settings size={17} /> Settings
          </div>
          <a href="https://github.com" target="_blank" rel="noreferrer" className="flex items-center gap-3">
            <span className="text-sm font-semibold">GH</span>
          </a>
          <p className="border-t border-slate-800 pt-5 text-[10px]">
            PixelForensics v1.0
          </p>
        </div>
      </aside>

      {/* MAIN */}
      <div className="min-w-0 flex-1">

        <header className="flex h-[70px] items-center justify-between border-b border-slate-800 px-5 md:px-10">
          <p className="text-sm text-slate-400">
            Workspace <span className="mx-2">/</span> Dashboard
          </p>

          <div className="flex items-center gap-2 text-xs text-emerald-400">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Backend configured
          </div>
        </header>

        <div className="mx-auto max-w-[1450px] space-y-8 p-5 md:p-10">

          {/* INTRO */}
          <section className="flex items-center justify-between">
            <div>
              <p className="text-xs font-bold tracking-[3px] text-indigo-400">
                DIGITAL IMAGE FORENSICS
              </p>
              <h1 className="mt-3 text-3xl font-bold tracking-tight md:text-4xl">
                Image Investigation Studio
              </h1>
              <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-400">
                Examine image integrity, identify suspicious patterns,
                and explore forensic evidence.
              </p>
            </div>
            <div className="hidden rounded-2xl bg-indigo-500/15 p-5 text-indigo-300 sm:block">
              <ShieldCheck size={35} />
            </div>
          </section>
          

          {/* UPLOAD AND TECHNIQUES */}
          <section className="grid gap-5 lg:grid-cols-[1.6fr_1fr]">

            <div className="rounded-2xl border border-slate-800 bg-[#111827] p-6">
              <div className="mb-6 flex items-center justify-between">
                <div>
                  <p className="text-[10px] font-bold tracking-widest text-slate-500">
                    NEW INVESTIGATION
                  </p>
                  <h2 className="mt-2 text-lg font-semibold">
                    Upload an image
                  </h2>
                  <p className="mt-1 text-xs text-slate-400">
                    Start a forensic examination.
                  </p>
                </div>
                <ImageIcon className="text-indigo-400" />
              </div>

              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);
                  selectFile(e.dataTransfer.files[0]);
                }}
                className={`flex min-h-[220px] flex-col items-center justify-center rounded-xl border border-dashed p-6 text-center transition ${
                  dragging
                    ? "border-indigo-400 bg-indigo-500/10"
                    : "border-slate-700 bg-[#0d1422]"
                }`}
              >
                <div className="mb-4 rounded-xl bg-indigo-500/15 p-4 text-indigo-300">
                  <Upload size={27} />
                </div>

                <h3 className="text-sm font-semibold">
                  Drag and drop your image here
                </h3>
                <p className="mt-2 text-xs text-slate-500">
                  or browse files from your device
                </p>

                <label className="mt-5 cursor-pointer rounded-lg border border-indigo-400/40 bg-indigo-500/15 px-5 py-2.5 text-xs font-semibold text-indigo-300 hover:bg-indigo-500/25">
                  Browse image
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    hidden
                    onChange={(e) => selectFile(e.target.files?.[0])}
                  />
                </label>

                <p className="mt-4 text-[10px] text-slate-500">
                  JPG, PNG, WebP · Maximum 10 MB
                </p>
              </div>

              {file && (
                <div className="mt-4 flex items-center justify-between rounded-lg border border-slate-700 p-3">
                  <div className="min-w-0">
                    <p className="break-all text-xs font-medium">{file.name}</p>
                    <p className="mt-1 text-[10px] text-slate-400">
                      {(file.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                  <button
                    onClick={() => {
                      setFile(null);
                      setPreview((old) => {
                        if (old) URL.revokeObjectURL(old);
                        return "";
                      });
                      setResult(null);
                      setError("");
                    }}
                    className="ml-3 text-xs text-slate-400 hover:text-red-400"
                  >
                    Remove
                  </button>
                </div>
              )}

              <button
                disabled={!file || loading}
                onClick={analyzeImage}
                className="mt-5 flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-500 py-3 text-xs font-semibold text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {loading && <LoaderCircle size={16} className="animate-spin" />}
                {loading ? "Analysing image..." : "Start forensic analysis"}
              </button>

              {error && (
                <div className="mt-4 flex gap-2 rounded-lg border border-red-900 bg-red-950/40 p-3 text-xs text-red-300">
                  <AlertCircle size={16} className="shrink-0" />
                  {error}
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#111827] p-6">
              <p className="text-[10px] font-bold tracking-widest text-slate-500">
                ANALYSIS ENGINE
              </p>
              <h2 className="mt-2 text-lg font-semibold">
                Three forensic techniques
              </h2>

              <div className="mt-7 space-y-7">
                <Technique
                  icon={<Layers size={19} />}
                  title="Error Level Analysis"
                  description="Visualise JPEG recompression differences."
                  color="text-purple-300 bg-purple-500/15"
                />
                <Technique
                  icon={<Search size={19} />}
                  title="Noise Residual Analysis"
                  description="Inspect high-frequency image variations."
                  color="text-blue-300 bg-blue-500/15"
                />
                <Technique
                  icon={<Copy size={19} />}
                  title="Copy-Move Detection"
                  description="Find potentially duplicated image features."
                  color="text-orange-300 bg-orange-500/15"
                />
              </div>
            </div>
          </section>

          {/* LOADING */}
          {loading && (
            <div className="flex items-center gap-4 rounded-xl border border-slate-800 bg-[#111827] p-6">
              <LoaderCircle size={25} className="animate-spin text-indigo-400" />
              <div>
                <p className="text-sm font-semibold">Examining your image...</p>
                <p className="mt-1 text-xs text-slate-400">
                  Running forensic analysis techniques.
                </p>
              </div>
            </div>
          )}

          {/* RESULTS */}
          {result && (
            <section id="analysis" className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-[10px] font-bold tracking-widest text-emerald-400">
                    INVESTIGATION COMPLETE
                  </p>
                  <h2 className="mt-2 text-2xl font-bold">
                    Analysis results
                  </h2>
                  <p className="mt-2 text-xs text-slate-400">
                    {result.filename} · {result.dimensions[0]} × {result.dimensions[1]} pixels
                  </p>
                </div>
                <button
                  onClick={generateAIInvestigation}
                  disabled={agentLoading}
                  className="flex items-center gap-2 rounded-lg border border-purple-500/50 bg-purple-500/15 px-4 py-2.5 text-xs font-semibold text-purple-300 transition hover:bg-purple-500/25 disabled:opacity-50"
                >
                  {agentLoading && (
                    <LoaderCircle size={16} className="animate-spin" />
                  )}
                  {agentLoading ? "Investigating..." : "AI Investigation"}
                </button>

                <div className="flex flex-wrap items-center gap-3">
                  <button
                    onClick={downloadReport}
                    className="flex items-center gap-2 rounded-lg border border-indigo-500/50 bg-indigo-500/15 px-4 py-2.5 text-xs font-semibold text-indigo-300 transition hover:bg-indigo-500/25"
                  >
                    <FileText size={16} />
                    Download PDF Report
                  </button>

                  <span className="rounded-full border border-emerald-700 bg-emerald-500/10 px-4 py-2 text-xs text-emerald-400">
                    Analysis complete
                  </span>
                </div>

              </div>

              <div className="grid gap-4 md:grid-cols-3">
                <Metric
                  icon={<Layers size={19} />}
                  title="ELA difference"
                  value={result.metrics.ela_max_difference}
                  description="Maximum pixel difference"
                />
                <Metric
                  icon={<Copy size={19} />}
                  title="Feature matches"
                  value={result.metrics.copy_move_matches}
                  description="Potential duplicated features"
                />
                <Metric
                  icon={<ScanSearch size={19} />}
                  title="Forensic checks"
                  value="3"
                  description="ELA, noise and ORB"
                />
              </div>

              {/* FORENSIC SUMMARY */}
              <div className="rounded-2xl border border-slate-800 bg-[#111827] p-6">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-[10px] font-bold tracking-widest text-indigo-400">
                      AUTOMATED INTERPRETATION
                    </p>
                    <h2 className="mt-2 text-xl font-bold">
                      Forensic Assessment
                    </h2>
                  </div>

                  <span
                    className={`rounded-full border px-4 py-2 text-xs font-semibold ${
                      result.forensic_summary.status === "REQUIRES_REVIEW"
                        ? "border-amber-700 bg-amber-500/10 text-amber-300"
                        : "border-slate-700 bg-slate-500/10 text-slate-300"
                    }`}
                  >
                    {result.forensic_summary.status.replaceAll("_", " ")}
                  </span>
                </div>

                <p className="mt-5 text-sm leading-7 text-slate-300">
                  {result.forensic_summary.overall_assessment}
                </p>

                {/* INDIVIDUAL FINDINGS */}
                <div className="mt-6 space-y-3">
                  <h3 className="text-xs font-semibold tracking-wider text-slate-400">
                    TECHNIQUE FINDINGS
                  </h3>

                  {result.forensic_summary.findings.map((finding, index) => (
                    <div
                      key={`${finding.technique}-${index}`}
                      className="rounded-xl border border-slate-800 bg-[#0d1422] p-4"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="text-sm font-semibold text-slate-100">
                          {finding.technique.replaceAll("_", " ")}
                        </p>

                        <span className="rounded-md bg-indigo-500/10 px-2 py-1 text-[10px] font-semibold text-indigo-300">
                          {finding.level.replaceAll("_", " ")}
                        </span>
                      </div>

                      <p className="mt-2 text-xs leading-6 text-slate-400">
                        {finding.observation}
                      </p>
                    </div>
                  ))}
                </div>

                {/* NOISE STATISTICS */}
                <div className="mt-6">
                  <h3 className="text-xs font-semibold tracking-wider text-slate-400">
                    NOISE RESIDUAL STATISTICS
                  </h3>

                  <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-4">
                    <div className="rounded-lg bg-[#0d1422] p-3">
                      <p className="text-[10px] text-slate-500">Mean residual</p>
                      <p className="mt-2 text-xl font-bold">
                        {result.forensic_summary.noise_statistics.mean_residual}
                      </p>
                    </div>

                    <div className="rounded-lg bg-[#0d1422] p-3">
                      <p className="text-[10px] text-slate-500">Std deviation</p>
                      <p className="mt-2 text-xl font-bold">
                        {result.forensic_summary.noise_statistics.std_residual}
                      </p>
                    </div>

                    <div className="rounded-lg bg-[#0d1422] p-3">
                      <p className="text-[10px] text-slate-500">95th percentile</p>
                      <p className="mt-2 text-xl font-bold">
                        {result.forensic_summary.noise_statistics.p95_residual}
                      </p>
                    </div>

                    <div className="rounded-lg bg-[#0d1422] p-3">
                      <p className="text-[10px] text-slate-500">Pixels above 20</p>
                      <p className="mt-2 text-xl font-bold">
                        {result.forensic_summary.noise_statistics.pixels_above_20_pct}%
                      </p>
                    </div>
                  </div>
                </div>

                {/* LIMITATIONS */}
                <details className="mt-6 rounded-xl border border-slate-800 bg-[#0d1422] p-4">
                  <summary className="cursor-pointer text-xs font-semibold text-slate-300">
                    Analysis limitations and caveats
                  </summary>

                  <ul className="mt-4 space-y-3 pl-4 text-xs leading-5 text-slate-400">
                    {result.forensic_summary.limitations.map((limitation, index) => (
                      <li key={index} className="list-disc">
                        {limitation}
                      </li>
                    ))}
                  </ul>
                </details>
              </div>

              <div className="flex gap-3 rounded-xl border border-amber-900/70 bg-amber-950/30 p-4 text-amber-300">
                <AlertCircle size={20} className="shrink-0" />
                <div>
                  <p className="text-xs font-semibold">Interpret results carefully</p>
                  <p className="mt-1 text-xs leading-5 text-amber-200/70">
                    These are forensic indicators, not proof of manipulation.
                    Compression and natural image textures can influence results.
                  </p>
                </div>
              </div>

              {/* IMAGE VIEWER */}
              <div className="rounded-2xl border border-slate-800 bg-[#111827] p-5 md:p-7">
                <p className="text-[10px] font-bold tracking-widest text-slate-500">
                  VISUAL INVESTIGATION
                </p>
                <h2 className="mb-5 mt-2 text-lg font-semibold">
                  Image examination
                </h2>

                <div className="mb-5 flex flex-wrap gap-2">
                  {[
                    ["original", "Original"],
                    ["ela", "ELA Map"],
                    ["noise", "Noise Map"],
                    ["copy_move", "Copy-Move"],
                    ["evidence_overlay", "Evidence Overlay"],
                  ].map(([key, label]) => (
                    <button
                      key={key}
                      onClick={() => setActiveTab(key)}
                      className={`rounded-lg border px-4 py-2 text-xs transition ${
                        activeTab === key
                          ? "border-indigo-500 bg-indigo-500/15 text-indigo-300"
                          : "border-slate-700 text-slate-400 hover:bg-slate-800"
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                <div className="flex min-h-[280px] items-center justify-center rounded-xl bg-[#080b12] p-5">
                  <img
                    src={analysisImages[activeTab]}
                    alt={`${activeTab} analysis`}
                    className="max-h-[500px] max-w-full rounded-lg object-contain"
                  />
                </div>

                <p className="mt-4 text-xs text-slate-400">
                  Displaying: {activeTab.replace("_", " ")}
                </p>
              </div>
              
              {/* EVIDENCE REGIONS */}
              <div className="rounded-2xl border border-slate-800 bg-[#111827] p-5 md:p-7">

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-[10px] font-bold tracking-widest text-orange-400">
                      DETECTED IMAGE PATTERNS
                    </p>
                    <h2 className="mt-2 text-lg font-semibold">
                      Evidence Region Analysis
                    </h2>
                    <p className="mt-1 text-xs text-slate-400">
                      Candidate regions identified from ELA thresholding.
                    </p>
                  </div>

                  <span className="rounded-full border border-orange-700 bg-orange-500/10 px-4 py-2 text-xs text-orange-300">
                    {result.evidence_regions.length} regions
                  </span>
                </div>

                <div className="mt-5 grid gap-4 sm:grid-cols-2">
                  <div className="rounded-xl bg-[#0d1422] p-4">
                    <p className="text-xs text-slate-500">
                      Candidate regions detected
                    </p>
                    <p className="mt-2 text-3xl font-bold text-orange-300">
                      {result.evidence_regions.length}
                    </p>
                  </div>

                  <div className="rounded-xl bg-[#0d1422] p-4">
                    <p className="text-xs text-slate-500">
                      ELA detection threshold
                    </p>
                    <p className="mt-2 text-3xl font-bold">
                      {result.evidence_threshold}
                    </p>
                  </div>
                </div>

                <div className="mt-7">
                  <h3 className="text-xs font-semibold tracking-wider text-slate-400">
                    TOP 10 CANDIDATE REGIONS
                  </h3>

                  <div className="mt-3 space-y-3">
                    {[...result.evidence_regions]
                      .sort((a, b) => b.area - a.area)
                      .slice(0, 10)
                      .map((region, index) => (
                        <div
                          key={`${region.x}-${region.y}-${index}`}
                          className="rounded-xl border border-slate-800 bg-[#0d1422] p-4"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <p className="text-sm font-semibold">
                              Region #{index + 1}
                            </p>
                            <span className="text-xs text-orange-300">
                              {region.area} candidate pixels
                            </span>
                          </div>

                          <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                            <div>
                              <p className="text-slate-500">Position</p>
                              <p className="mt-1 text-slate-200">
                                ({region.x}, {region.y})
                              </p>
                            </div>

                            <div>
                              <p className="text-slate-500">Dimensions</p>
                              <p className="mt-1 text-slate-200">
                                {region.width} × {region.height}
                              </p>
                            </div>

                            <div>
                              <p className="text-slate-500">Center</p>
                              <p className="mt-1 text-slate-200">
                                ({region.center.x}, {region.center.y})
                              </p>
                            </div>

                            <div>
                              <p className="text-slate-500">Image area</p>
                              <p className="mt-1 text-slate-200">
                                {region.area_percentage.toFixed(4)}%
                              </p>
                            </div>
                          </div>
                        </div>
                      ))}
                  </div>
                </div>

                <details className="mt-5 rounded-xl border border-slate-800 bg-[#0d1422] p-4">
                  <summary className="cursor-pointer text-xs font-semibold text-slate-300">
                    View all {result.evidence_regions.length} candidate regions
                  </summary>

                  <div className="mt-4 max-h-[400px] space-y-2 overflow-y-auto">
                    {result.evidence_regions.map((region, index) => (
                      <div
                        key={`${region.x}-${region.y}-${index}`}
                        className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 py-3 text-xs"
                      >
                        <span className="font-medium text-slate-200">
                          Region #{index + 1}
                        </span>

                        <span className="text-slate-400">
                          X: {region.x} · Y: {region.y}
                        </span>

                        <span className="text-slate-400">
                          {region.width} × {region.height}
                        </span>

                        <span className="text-orange-300">
                          {region.area} px
                        </span>
                      </div>
                    ))}
                  </div>
                </details>

                <p className="mt-5 text-[11px] leading-5 text-slate-500">
                  These regions represent areas with elevated ELA differences.
                  They are candidates for closer inspection, not confirmed image
                  manipulations. Area percentage refers to detected candidate pixels,
                  not the bounding-box size.
                </p>
              </div>
              {agentError && (
                <div className="flex gap-2 rounded-lg border border-red-900 bg-red-950/40 p-4 text-sm text-red-300">
                  <AlertCircle size={18} className="shrink-0" />
                  {agentError}
                </div>
              )}

              {aiReport && (
                <div className="rounded-2xl border border-purple-500/30 bg-[#111827] p-6">
                  <div className="flex items-center gap-3">
                    <div className="rounded-xl bg-purple-500/15 p-3 text-purple-300">
                      <ShieldCheck size={23} />
                    </div>
                    <div>
                      <p className="text-[10px] font-bold tracking-widest text-purple-400">
                        STRANDS AGENT · LLAMA 3.2
                      </p>
                      <h2 className="mt-1 text-xl font-bold">
                        AI Investigation Report
                      </h2>
                    </div>
                  </div>

                  <div className="mt-6 whitespace-pre-wrap text-sm leading-7 text-slate-300">
                    {aiReport}
                  </div>
                </div>
              )}
              <div id="report" className="rounded-xl border border-slate-800 bg-[#111827] p-5">
                <h3 className="text-sm font-semibold">Investigation details</h3>
                <p className="mt-2 text-xs text-slate-400">
                  Image dimensions: {result.dimensions[0]} × {result.dimensions[1]} pixels.
                  ELA maximum difference: {result.metrics.ela_max_difference}.
                  Copy-move feature matches: {result.metrics.copy_move_matches}.
                </p>
              </div>
            </section>
          )}

          {!result && !loading && (
            <div className="rounded-2xl border border-dashed border-slate-800 px-5 py-12 text-center">
              <div className="mx-auto mb-4 w-fit rounded-xl bg-indigo-500/10 p-4 text-indigo-300">
                <ImageIcon size={25} />
              </div>
              <h3 className="text-sm font-semibold">
                Your investigation starts here
              </h3>
              <p className="mx-auto mt-2 max-w-md text-xs leading-6 text-slate-500">
                Upload an image to generate forensic visualisations
                and analysis measurements.
              </p>
            </div>
          )}
          {result?.storage && (
            <div className="mt-4 flex items-center gap-3 rounded-xl border border-green-500/30 bg-green-500/10 p-4">
              <ShieldCheck className="h-6 w-6 text-green-500" />

              <div>
                <p className="font-semibold text-green-500">
                  Stored securely in AWS S3
                </p>
                <p className="text-sm text-gray-400">
                  Your image has been uploaded successfully.
                </p>
                <p className="text-xs text-gray-500">
                  Bucket: {result.storage.bucket}
                </p>
              </div>
            </div>
          )}
          <footer className="flex flex-wrap justify-between gap-3 border-t border-slate-800 pt-6 text-[10px] text-slate-500">
            <span>PixelForensics · AI-assisted image forensics</span>
            <span>Built for Winter Hacks</span>
          </footer>
        </div>
      </div>
    </main>
  );
}

function Technique({
  icon,
  title,
  description,
  color,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  color: string;
}) {
  return (
    <div className="flex items-center gap-3">
      <div className={`rounded-xl p-3 ${color}`}>{icon}</div>
      <div>
        <p className="text-xs font-semibold">{title}</p>
        <p className="mt-1 text-[11px] leading-5 text-slate-400">
          {description}
        </p>
      </div>
    </div>
  );
}

function Metric({
  icon,
  title,
  value,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  value: string | number;
  description: string;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">
      <div className="flex items-center justify-between text-xs text-slate-400">
        {title}
        <span className="text-indigo-300">{icon}</span>
      </div>
      <h3 className="mt-5 text-3xl font-bold">{value}</h3>
      <p className="mt-2 text-[11px] text-slate-500">{description}</p>
    </div>
  );
}
