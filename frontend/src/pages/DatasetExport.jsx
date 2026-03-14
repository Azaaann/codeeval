import { useState, useEffect } from "react";
import { getDatasetStats, exportDataset } from "../api/client";
import StatsBar from "../components/StatsBar";

const FORMATS = [
  { value: "raw", label: "Raw JSONL" },
  { value: "openai", label: "OpenAI (messages)" },
  { value: "anthropic", label: "Anthropic (chosen/rejected)" },
];

export default function DatasetExport() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [format, setFormat] = useState("raw");
  const [minAnnotations, setMinAnnotations] = useState(2);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    getDatasetStats()
      .then((res) => setStats(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  async function handleDownload() {
    setDownloading(true);
    try {
      const res = await exportDataset({
        format,
        min_annotations: minAnnotations,
      });
      const url = window.URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `dataset-${format}.jsonl`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      alert("Failed to export dataset");
    } finally {
      setDownloading(false);
    }
  }

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-10 text-gray-500">Loading...</div>
    );
  }

  const statCards = stats
    ? [
        { label: "Total PRs", value: stats.total_prs, color: "text-white" },
        { label: "Ready", value: stats.ready_prs, color: "text-green-400" },
        { label: "Fully Annotated", value: stats.annotated_prs, color: "text-blue-400" },
        { label: "Pending", value: stats.pending_annotation, color: "text-amber-400" },
      ]
    : [];

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-white mb-6">Dataset Export</h1>

      <StatsBar stats={statCards} />

      {stats?.kappa !== null && stats?.kappa !== undefined && (
        <div className="mt-6 bg-gray-900 border border-gray-800 rounded-xl p-4">
          <div className="flex items-center gap-3">
            <span className="text-sm text-gray-400">Inter-annotator Agreement (Cohen's Kappa):</span>
            <span
              className={`text-lg font-bold ${
                stats.kappa >= 0.6
                  ? "text-green-400"
                  : stats.kappa >= 0.4
                    ? "text-amber-400"
                    : "text-red-400"
              }`}
            >
              {stats.kappa.toFixed(3)}
            </span>
            {stats.kappa < 0.4 && (
              <span className="text-xs text-red-400 bg-red-900/30 border border-red-800 px-2 py-0.5 rounded">
                Low agreement -- consider reviewing annotation guidelines
              </span>
            )}
          </div>
        </div>
      )}

      <div className="mt-8 bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-lg font-semibold text-white mb-5">Export Settings</h2>

        <div className="flex flex-col gap-5 max-w-md">
          <div>
            <label className="block text-sm font-medium text-gray-400 mb-2">Format</label>
            <div className="flex gap-2">
              {FORMATS.map((f) => (
                <button
                  key={f.value}
                  onClick={() => setFormat(f.value)}
                  className={`px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    format === f.value
                      ? "bg-blue-600 text-white"
                      : "bg-gray-800 text-gray-400 hover:bg-gray-700"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-400 mb-2">
              Minimum Annotations per PR
            </label>
            <input
              type="number"
              min={1}
              max={10}
              value={minAnnotations}
              onChange={(e) => setMinAnnotations(parseInt(e.target.value) || 1)}
              className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white w-24 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <button
            onClick={handleDownload}
            disabled={downloading}
            className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-medium py-2.5 px-5 rounded-lg text-sm transition-colors w-fit"
          >
            {downloading ? "Downloading..." : "Download Dataset"}
          </button>
        </div>
      </div>
    </div>
  );
}
