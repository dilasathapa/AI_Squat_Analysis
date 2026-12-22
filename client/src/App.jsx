
import { useEffect, useRef, useState } from "react";
import {
  Activity,
  UploadCloud,
  Video,
  Trash2,
  Play,
  AlertCircle,
  LoaderCircle,
  Dumbbell,
  ScanLine,
  Repeat2,
  ClipboardCheck,
  CheckCircle2,
  CircleAlert,
  HelpCircle,
  RotateCcw,
  Clock,
  Gauge,
} from "lucide-react";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const MAX_FILE_SIZE = 100 * 1024 * 1024;
const ACCEPTED_TYPES = ["video/mp4", "video/quicktime"];

function formatTime(seconds) {
  if (seconds === null || seconds === undefined) return "N/A";
  return `${Number(seconds).toFixed(2)}s`;
}

function StatusBadge({ status }) {
  const config = {
    meets_standard: {
      label: "Meets standard",
      icon: CheckCircle2,
      style: "bg-emerald-50 text-emerald-700",
    },
    does_not_meet_standard: {
      label: "Needs improvement",
      icon: CircleAlert,
      style: "bg-red-50 text-red-700",
    },
    cannot_assess: {
      label: "Cannot assess",
      icon: HelpCircle,
      style: "bg-amber-50 text-amber-700",
    },
  };

  const item = config[status] || config.cannot_assess;
  const Icon = item.icon;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${item.style}`}
    >
      <Icon size={14} />
      {item.label}
    </span>
  );
}

function Measurement({ measurement }) {
  if (!measurement || Object.keys(measurement).length === 0) {
    return <p className="text-sm text-gray-400">No measurement available.</p>;
  }

  return (
    <div className="mt-2 space-y-1.5">
      {Object.entries(measurement).map(([key, value]) => (
        <div
          key={key}
          className="flex flex-wrap justify-between gap-2 text-sm"
        >
          <span className="text-gray-500">
            {key.replaceAll("_", " ")}
          </span>
          <span className="font-medium text-gray-800">
            {typeof value === "object"
              ? JSON.stringify(value)
              : String(value)}
          </span>
        </div>
      ))}
    </div>
  );
}

function App() {
  const inputRef = useRef(null);
  const previewVideoRef = useRef(null);
  const selectionStartRef = useRef(null);

  const [barbellRoi, setBarbellRoi] = useState(null);
  const [draftRoi, setDraftRoi] = useState(null);

  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [dragging, setDragging] = useState(false);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!file) {
      setPreviewUrl("");
      return;
    }

    const url = URL.createObjectURL(file);
    setPreviewUrl(url);

    return () => URL.revokeObjectURL(url);
  }, [file]);

  const selectFile = (selectedFile) => {
    setError("");
    setResult(null);
    setStatus("idle");

    if (!selectedFile) return;

    const isAccepted =
      ACCEPTED_TYPES.includes(selectedFile.type) ||
      /\.(mp4|mov)$/i.test(selectedFile.name);

    if (!isAccepted) {
      setError("Please select an MP4 or MOV video.");
      return;
    }

    if (selectedFile.size > MAX_FILE_SIZE) {
      setError("The video is too large. Please choose a file under 100 MB.");
      return;
    }

    setFile(selectedFile);
  };

  const getVideoPoint = (event) => {
    const video = previewVideoRef.current;

    if (!video || !video.videoWidth || !video.videoHeight) {
      return null;
    }

    const rect = video.getBoundingClientRect();

    const scaleX = video.videoWidth / rect.width;
    const scaleY = video.videoHeight / rect.height;

    const x = Math.max(
      0,
      Math.min(video.videoWidth, (event.clientX - rect.left) * scaleX)
    );

    const y = Math.max(
      0,
      Math.min(video.videoHeight, (event.clientY - rect.top) * scaleY)
    );

    return { x, y };
  };

  const handleSelectionStart = (event) => {
    if (status === "processing") return;

    const point = getVideoPoint(event);
    if (!point) return;

    event.currentTarget.setPointerCapture(event.pointerId);

    selectionStartRef.current = point;

    setBarbellRoi(null);
    setDraftRoi({
      x: point.x,
      y: point.y,
      width: 0,
      height: 0,
    });
  };

  const handleSelectionMove = (event) => {
    if (!selectionStartRef.current) return;

    const point = getVideoPoint(event);
    if (!point) return;

    const start = selectionStartRef.current;

    setDraftRoi({
      x: Math.min(start.x, point.x),
      y: Math.min(start.y, point.y),
      width: Math.abs(point.x - start.x),
      height: Math.abs(point.y - start.y),
    });
  };

  const handleSelectionEnd = (event) => {
    if (!selectionStartRef.current) return;

    const point = getVideoPoint(event);
    const start = selectionStartRef.current;

    selectionStartRef.current = null;

    if (!point) return;

    const roi = {
      x: Math.round(Math.min(start.x, point.x)),
      y: Math.round(Math.min(start.y, point.y)),
      width: Math.round(Math.abs(point.x - start.x)),
      height: Math.round(Math.abs(point.y - start.y)),
    };

    if (roi.width < 5 || roi.height < 5) {
      setDraftRoi(null);
      setError("Please draw a larger rectangle around the barbell.");
      return;
    }

    setDraftRoi(null);
    setBarbellRoi(roi);
    setError("");
  };

  const clearBarbellSelection = () => {
    setBarbellRoi(null);
    setDraftRoi(null);
    selectionStartRef.current = null;
  };

  const handleFileInput = (event) => {
    selectFile(event.target.files?.[0]);
    event.target.value = "";
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    selectFile(event.dataTransfer.files?.[0]);
  };

  const removeFile = () => {
    setFile(null);
    setResult(null);
    setError("");
    setStatus("idle");

    if (inputRef.current) inputRef.current.value = "";
  };

  const analyseVideo = async () => {
    if (!file) return;

    setStatus("processing");
    setError("");
    setResult(null);

    try {
      const formData = new FormData();

      formData.append("file", file);

      formData.append("barbell_x", Math.round(barbellRoi.x));
      formData.append("barbell_y", Math.round(barbellRoi.y));
      formData.append("barbell_width", Math.round(barbellRoi.width));
      formData.append("barbell_height", Math.round(barbellRoi.height));

      const response = await fetch(`${API_BASE_URL}/api/v1/analyze`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.detail || "Analysis failed.");
      }

      setResult(data);
      setStatus("completed");
    } catch (err) {
      setError(
        err.message ||
          "Unable to connect to the analysis server. Please try again."
      );
      setStatus("error");
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(1)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const videoUrl = result?.annotated_video_url
    ? `${API_BASE_URL}${result.annotated_video_url}`
    : "";

  const repetitionAnalysis = result?.repetition_analysis;
  const assessment = result?.assessment;
  const findings = assessment?.findings || [];
  const summary = assessment?.assessment_summary || {};

  const repetitions = repetitionAnalysis?.repetitions || [];

  const findingsByRep = (rep) =>
    findings.filter((finding) => finding.repetition === rep);

  return (
    <div className="min-h-screen bg-[#f7f9f7] text-[#17221d]">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
              <Activity size={23} />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">SquatIQ</h1>
              <p className="text-xs text-gray-500">
                Intelligent squat form analysis
              </p>
            </div>
          </div>

          <div className="hidden items-center gap-2 rounded-full bg-emerald-50 px-3 py-2 text-sm font-medium text-emerald-700 sm:flex">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            Movement analysis
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-5 py-12 sm:py-16">
        <section className="mx-auto max-w-2xl text-center">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-emerald-100 bg-white px-3 py-1.5 text-xs font-semibold text-emerald-700">
            <Dumbbell size={14} />
            YOUR PERSONAL SQUAT ANALYSIS
          </div>

          <h2 className="text-4xl font-bold tracking-tight sm:text-5xl">
            Understand your{" "}
            <span className="text-emerald-600">squat.</span>
          </h2>

          <p className="mt-5 text-base leading-7 text-gray-600 sm:text-lg">
            Upload a side-view recording to analyse your squat technique,
            identify repetitions and receive evidence-based feedback.
          </p>
        </section>

        <section className="mx-auto mt-10 max-w-2xl rounded-2xl border border-gray-200 bg-white p-5 shadow-sm sm:p-8">
          <div className="mb-5">
            <h3 className="text-lg font-semibold">Upload your video</h3>
            <p className="mt-1 text-sm text-gray-500">
              Choose a recording of your barbell squat.
            </p>
          </div>

          {!file ? (
            <div
              onDragOver={(event) => {
                event.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              className={`rounded-xl border-2 border-dashed px-5 py-12 text-center transition ${
                dragging
                  ? "border-emerald-500 bg-emerald-50"
                  : "border-gray-300 bg-gray-50 hover:border-emerald-400"
              }`}
            >
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
                <UploadCloud size={28} />
              </div>

              <h4 className="mt-5 font-semibold">
                Drag and drop your video here
              </h4>

              <p className="mt-2 text-sm text-gray-500">
                or select a video from your device
              </p>

              <button
                type="button"
                onClick={() => inputRef.current?.click()}
                className="mt-6 rounded-lg bg-emerald-600 px-5 py-3 text-sm font-semibold text-white hover:bg-emerald-700"
              >
                Choose video
              </button>

              <input
                ref={inputRef}
                type="file"
                accept=".mp4,.mov,video/mp4,video/quicktime"
                onChange={handleFileInput}
                className="hidden"
              />

              <p className="mt-5 text-xs text-gray-400">
                MP4 or MOV · Maximum file size 100 MB
              </p>
            </div>
          ) : (
            <div className="overflow-hidden rounded-xl border border-gray-200">
              {previewUrl && (
                <div className="border-b border-gray-200 p-4">
                  <div className="mb-3">
                    <h4 className="text-sm font-semibold">
                      Select the barbell
                    </h4>
                    <p className="mt-1 text-xs leading-5 text-gray-500">
                      Draw a rectangle around the barbell shaft in the first frame.
                      Include a small area around the shaft to help the tracker follow it.
                    </p>
                  </div>

                  <div className="flex justify-center overflow-hidden rounded-lg bg-black">
                    <div className="relative inline-block max-w-full">
                      <video
                        ref={previewVideoRef}
                        src={previewUrl}
                        muted
                        playsInline
                        preload="metadata"
                        onLoadedMetadata={(event) => {
                          event.currentTarget.currentTime = 0;
                        }}
                        className="block max-h-[420px] max-w-full"
                      />

                      <div
                        className="absolute inset-0 cursor-crosshair touch-none"
                        onPointerDown={handleSelectionStart}
                        onPointerMove={handleSelectionMove}
                        onPointerUp={handleSelectionEnd}
                        onPointerCancel={() => {
                          selectionStartRef.current = null;
                          setDraftRoi(null);
                        }}
                      >
                        {(barbellRoi || draftRoi) && (() => {
                          const roi = barbellRoi || draftRoi;
                          const video = previewVideoRef.current;

                          if (!video?.videoWidth || !video?.videoHeight) {
                            return null;
                          }

                          return (
                            <div
                              className="absolute border-2 border-emerald-400 bg-emerald-400/20"
                              style={{
                                left: `${(roi.x / video.videoWidth) * 100}%`,
                                top: `${(roi.y / video.videoHeight) * 100}%`,
                                width: `${(roi.width / video.videoWidth) * 100}%`,
                                height: `${(roi.height / video.videoHeight) * 100}%`,
                              }}
                            />
                          );
                        })()}
                      </div>
                    </div>
                  </div>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                    {barbellRoi ? (
                      <p className="text-sm font-medium text-emerald-700">
                        ✓ Barbell area selected
                      </p>
                    ) : (
                      <p className="text-sm text-amber-700">
                        No barbell area selected yet.
                      </p>
                    )}

                    <button
                      type="button"
                      onClick={clearBarbellSelection}
                      className="rounded-lg border border-gray-300 px-3 py-2 text-xs font-semibold text-gray-600 hover:bg-gray-50"
                    >
                      Clear selection
                    </button>
                  </div>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3 p-4">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="rounded-lg bg-emerald-50 p-3 text-emerald-700">
                    <Video size={22} />
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">
                      {file.name}
                    </p>
                    <p className="text-xs text-gray-500">
                      {formatFileSize(file.size)}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={removeFile}
                  disabled={status === "processing"}
                  className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-red-600 hover:bg-red-50 disabled:opacity-50"
                >
                  <Trash2 size={16} />
                  Remove
                </button>
              </div>
            </div>
          )}

          {error && (
            <div className="mt-4 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle size={18} className="mt-0.5 shrink-0" />
              <p>{error}</p>
            </div>
          )}

          <button
            type="button"
            onClick={analyseVideo}
            disabled={!file || !barbellRoi || status === "processing"}
            className="mt-5 flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-5 py-3.5 font-semibold text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-gray-300"
          >
            {status === "processing" ? (
              <>
                <LoaderCircle className="animate-spin" size={19} />
                Processing video...
              </>
            ) : (
              <>
                <Play size={18} />
                Analyse my squat and track barbell
              </>
            )}
          </button>

          {status === "processing" && (
            <p className="mt-3 text-center text-sm text-gray-500">
              Detecting body landmarks and analysing your repetitions. This
              may take a little while.
            </p>
          )}

          {status === "completed" && (
            <div className="mt-4 flex items-center gap-2 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">
              <CheckCircle2 size={18} />
              Video analysis completed successfully.
            </div>
          )}
        </section>

        {result && (
          <section className="mt-10 space-y-6">
            <div>
              <h3 className="text-2xl font-bold">Analysis results</h3>
              <p className="mt-1 text-sm text-gray-500">
                Review your detected repetitions and movement evidence.
              </p>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="rounded-xl border border-gray-200 bg-white p-5">
                <Repeat2 className="text-emerald-600" size={23} />
                <p className="mt-3 text-3xl font-bold">
                  {repetitionAnalysis?.total_reps ?? 0}
                </p>
                <p className="mt-1 text-sm text-gray-500">
                  Repetitions detected
                </p>
              </div>

              <div className="rounded-xl border border-gray-200 bg-white p-5">
                <ScanLine className="text-emerald-600" size={23} />
                <p className="mt-3 text-3xl font-bold">
                  {(
                    (result.video_info?.pose_detection_rate || 0) * 100
                  ).toFixed(1)}
                  %
                </p>
                <p className="mt-1 text-sm text-gray-500">
                  Frames with detected pose
                </p>
              </div>

              <div className="rounded-xl border border-gray-200 bg-white p-5">
                <Gauge className="text-emerald-600" size={23} />
                <p className="mt-3 text-3xl font-bold">
                  {result.video_info?.fps || "N/A"}
                </p>
                <p className="mt-1 text-sm text-gray-500">
                  Video FPS
                </p>
              </div>
            </div>

            {result.barbell_tracking && (
              <div className="rounded-xl border border-gray-200 bg-white p-5">
                <div className="flex items-center justify-between gap-3">
                  <h4 className="font-semibold">Barbell tracking</h4>

                  <span className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    result.barbell_tracking.status === "tracking"
                      ? "bg-emerald-50 text-emerald-700"
                      : "bg-amber-50 text-amber-700"
                  }`}>
                    {result.barbell_tracking.status}
                  </span>
                </div>

                <p className="mt-2 text-sm text-gray-600">
                  Successfully tracked across{" "}
                  <strong>
                    {result.barbell_tracking.tracked_frames ?? 0}
                  </strong>{" "}
                  frames.
                </p>

                <p className="mt-1 text-xs text-gray-500">
                  Tracking uses the manually selected visual region and CSRT
                  object tracking. It does not independently identify the barbell.
                </p>
              </div>
            )}

            {videoUrl && (
              <div className="rounded-xl border border-gray-200 bg-white p-5">
                <h4 className="mb-3 font-semibold">Annotated squat video</h4>
                <video
                  src={videoUrl}
                  controls
                  className="max-h-[520px] w-full rounded-lg bg-black object-contain"
                />
                <p className="mt-2 text-xs text-gray-500">
                  Skeleton landmarks and movement annotations generated by
                  the pose-analysis pipeline.
                </p>
              </div>
            )}

            <div className="rounded-xl border border-gray-200 bg-white p-5">
              <h4 className="font-semibold">Assessment overview</h4>

              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                <div className="rounded-lg bg-emerald-50 p-4">
                  <p className="text-2xl font-bold text-emerald-700">
                    {summary.meets_standard ?? 0}
                  </p>
                  <p className="text-xs text-emerald-700">
                    Meets standard
                  </p>
                </div>

                <div className="rounded-lg bg-red-50 p-4">
                  <p className="text-2xl font-bold text-red-700">
                    {summary.does_not_meet_standard ?? 0}
                  </p>
                  <p className="text-xs text-red-700">
                    Needs improvement
                  </p>
                </div>

                <div className="rounded-lg bg-amber-50 p-4">
                  <p className="text-2xl font-bold text-amber-700">
                    {summary.cannot_assess ?? 0}
                  </p>
                  <p className="text-xs text-amber-700">
                    Cannot assess
                  </p>
                </div>
              </div>
            </div>

            <div className="space-y-5">
              <h4 className="text-xl font-bold">Repetition breakdown</h4>

              {repetitions.length === 0 && (
                <div className="rounded-xl border border-gray-200 bg-white p-5 text-sm text-gray-500">
                  No complete squat repetitions were detected in this video.
                </div>
              )}

              {repetitions.map((rep, index) => {
                const repFindings = findingsByRep(index + 1);

                return (
                  <div
                    key={index}
                    className="overflow-hidden rounded-xl border border-gray-200 bg-white"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 p-5">
                      <div>
                        <h5 className="font-semibold">
                          Repetition {index + 1}
                        </h5>
                        <p className="mt-1 text-xs text-gray-500">
                          {formatTime(rep.start_time)} –{" "}
                          {formatTime(rep.end_time)}
                        </p>
                      </div>

                      <div className="rounded-lg bg-emerald-50 px-3 py-2 text-sm font-semibold text-emerald-700">
                        Bottom: {formatTime(rep.bottom_time)}
                      </div>
                    </div>

                    <div className="divide-y divide-gray-100">
                      {repFindings.map((finding, findingIndex) => (
                        <div key={`${finding.criterion_id}-${findingIndex}`} className="p-5">
                          <div className="flex flex-wrap items-center justify-between gap-3">
                            <h6 className="font-semibold">
                              {finding.criterion_name}
                            </h6>
                            <StatusBadge status={finding.status} />
                          </div>

                          <p className="mt-3 text-sm leading-6 text-gray-600">
                            {finding.explanation}
                          </p>

                          <div className="mt-4 rounded-lg bg-gray-50 p-3">
                            <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                              Observed measurement
                            </p>
                            <Measurement
                              measurement={finding.observed_measurement}
                            />
                          </div>

                          <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-gray-500">
                            <Clock size={14} />
                            Timestamp: {formatTime(finding.timestamp_seconds)}
                            <span>·</span>
                            Frame: {finding.frame_number ?? "N/A"}
                          </div>

                          {finding.actionable_feedback && (
                            <div className="mt-3 rounded-lg border border-emerald-100 bg-emerald-50 p-3">
                              <p className="text-xs font-semibold text-emerald-800">
                                Feedback
                              </p>
                              <p className="mt-1 text-sm leading-5 text-emerald-900">
                                {finding.actionable_feedback}
                              </p>
                            </div>
                          )}

                          {finding.uncertainty && (
                            <p className="mt-2 text-xs text-gray-500">
                              Uncertainty: {finding.uncertainty}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50 p-5">
              <div className="flex items-center gap-2 font-semibold text-amber-900">
                <AlertCircle size={18} />
                Important assessment limitation
              </div>

              <p className="mt-2 text-sm leading-6 text-amber-900">
                This system uses 2D pose landmarks and the supplied squat
                reference. Some criteria require a different camera angle
                or visual evidence that the current model cannot reliably
                identify. A "Cannot assess" result means there is
                insufficient evidence; it does not mean the movement is
                incorrect.
              </p>
            </div>

            <button
              type="button"
              onClick={removeFile}
              className="flex items-center justify-center gap-2 rounded-lg border border-gray-300 bg-white px-5 py-3 text-sm font-semibold text-gray-700 hover:bg-gray-50"
            >
              <RotateCcw size={16} />
              Analyse another video
            </button>
          </section>
        )}

        <section className="mx-auto mt-10 grid max-w-2xl grid-cols-1 gap-4 sm:grid-cols-3">
          {[
            {
              icon: ScanLine,
              title: "Pose tracking",
              description: "Track visible body landmarks",
            },
            {
              icon: Repeat2,
              title: "Rep detection",
              description: "Identify squat repetitions",
            },
            {
              icon: ClipboardCheck,
              title: "Form feedback",
              description: "Review evidence-based criteria",
            },
          ].map((feature) => {
            const Icon = feature.icon;

            return (
              <div
                key={feature.title}
                className="rounded-xl border border-gray-200 bg-white p-4"
              >
                <Icon size={21} className="text-emerald-600" />
                <h4 className="mt-3 text-sm font-semibold">
                  {feature.title}
                </h4>
                <p className="mt-1 text-xs leading-5 text-gray-500">
                  {feature.description}
                </p>
              </div>
            );
          })}
        </section>

        <p className="mx-auto mt-8 max-w-2xl text-center text-xs leading-5 text-gray-400">
          For more reliable analysis, record from the side with your full
          body, feet and barbell visible. Some movement criteria may not be
          assessable from a single camera angle.
        </p>
      </main>
    </div>
  );
}

export default App;
