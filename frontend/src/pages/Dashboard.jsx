import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { getDatasetStats, getMyAnnotations, getNextPR } from "../api/client";
import StatsBar from "../components/StatsBar";
import ProgressRing from "../components/ProgressRing";

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [annotations, setAnnotations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [navigating, setNavigating] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([getDatasetStats(), getMyAnnotations()])
      .then(([statsRes, annRes]) => {
        setStats(statsRes.data);
        setAnnotations(annRes.data);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  async function handleAnnotateNext() {
    setNavigating(true);
    try {
      const res = await getNextPR();
      if (res.data && res.data.id) {
        navigate(`/annotate/${res.data.id}`);
      } else {
        alert("No PRs available for annotation");
      }
    } catch {
      alert("Failed to fetch next PR");
    } finally {
      setNavigating(false);
    }
  }

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-10">
        <div className="text-gray-500">Loading dashboard...</div>
      </div>
    );
  }

  const statCards = stats
    ? [
        { label: "Total PRs", value: stats.total_prs, color: "text-white" },
        { label: "Ready", value: stats.ready_prs, color: "text-green-400" },
        { label: "Annotated", value: stats.annotated_prs, color: "text-blue-400" },
        { label: "Pending", value: stats.pending_annotation, color: "text-amber-400" },
      ]
    : [];

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <div className="flex items-center justify-between mb-8">
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <button
          onClick={handleAnnotateNext}
          disabled={navigating}
          className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-medium py-2.5 px-5 rounded-lg text-sm transition-colors"
        >
          {navigating ? "Loading..." : "Annotate Next PR"}
        </button>
      </div>

      <StatsBar stats={statCards} />

      <div className="mt-8 flex items-center gap-6">
        {stats && (
          <ProgressRing
            current={stats.annotated_prs}
            total={stats.ready_prs || 1}
            size={100}
          />
        )}
        <div>
          <div className="text-sm text-gray-500">Your annotations</div>
          <div className="text-3xl font-bold text-white">{annotations.length}</div>
        </div>
      </div>

      <div className="mt-10">
        <h2 className="text-lg font-semibold text-white mb-4">Recent Annotations</h2>
        {annotations.length === 0 ? (
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 text-gray-500 text-sm text-center">
            No annotations yet. Click "Annotate Next PR" to get started.
          </div>
        ) : (
          <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-800">
                  <th className="text-left px-4 py-3 text-gray-500 font-medium">PR</th>
                  <th className="text-left px-4 py-3 text-gray-500 font-medium">Decision</th>
                  <th className="text-left px-4 py-3 text-gray-500 font-medium">Time</th>
                  <th className="text-left px-4 py-3 text-gray-500 font-medium">Date</th>
                </tr>
              </thead>
              <tbody>
                {annotations.slice(0, 10).map((ann) => (
                  <tr
                    key={ann.id}
                    onClick={() => navigate(`/annotate/${ann.pr_id}`)}
                    className="border-b border-gray-800/50 hover:bg-gray-800/30 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-3 text-gray-300 font-mono text-xs">
                      {ann.pr_id.slice(0, 8)}
                    </td>
                    <td className="px-4 py-3">
                      {ann.both_bad ? (
                        <span className="text-red-400">Both Bad</span>
                      ) : (
                        <span className="text-green-400">Preferred</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-gray-400">
                      {ann.time_spent_sec ? `${ann.time_spent_sec}s` : "--"}
                    </td>
                    <td className="px-4 py-3 text-gray-500">
                      {new Date(ann.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
