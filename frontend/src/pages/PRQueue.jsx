import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { getPRs } from "../api/client";

const STATUSES = [
  { value: "", label: "All Statuses" },
  { value: "pending", label: "Pending" },
  { value: "generating", label: "Generating" },
  { value: "ready", label: "Ready" },
  { value: "skipped", label: "Skipped" },
];

const STATUS_COLORS = {
  pending: "text-yellow-400 bg-yellow-400/10",
  generating: "text-purple-400 bg-purple-400/10",
  ready: "text-green-400 bg-green-400/10",
  skipped: "text-gray-400 bg-gray-400/10",
};

export default function PRQueue() {
  const [prs, setPrs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("");
  const [repoSearch, setRepoSearch] = useState("");
  const [page, setPage] = useState(1);
  const navigate = useNavigate();

  const fetchPRs = useCallback(() => {
    setLoading(true);
    const params = { page, page_size: 20 };
    if (statusFilter) params.status = statusFilter;
    if (repoSearch) params.repo = repoSearch;

    getPRs(params)
      .then((res) => setPrs(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [page, statusFilter, repoSearch]);

  useEffect(() => {
    fetchPRs();
  }, [fetchPRs]);

  useEffect(() => {
    setPage(1);
  }, [statusFilter, repoSearch]);

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-white mb-6">PR Queue</h1>

      <div className="flex items-center gap-3 mb-6">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          {STATUSES.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
        <input
          type="text"
          placeholder="Search repository..."
          value={repoSearch}
          onChange={(e) => setRepoSearch(e.target.value)}
          className="bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-300 w-64 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-gray-500 text-sm">Loading...</div>
        ) : prs.length === 0 ? (
          <div className="p-8 text-center text-gray-500 text-sm">No pull requests found</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800">
                <th className="text-left px-4 py-3 text-gray-500 font-medium">Repository</th>
                <th className="text-left px-4 py-3 text-gray-500 font-medium">PR #</th>
                <th className="text-left px-4 py-3 text-gray-500 font-medium">Title</th>
                <th className="text-left px-4 py-3 text-gray-500 font-medium">Status</th>
                <th className="text-left px-4 py-3 text-gray-500 font-medium">Annotations</th>
                <th className="text-left px-4 py-3 text-gray-500 font-medium">Date</th>
              </tr>
            </thead>
            <tbody>
              {prs.map((pr) => (
                <tr
                  key={pr.id}
                  onClick={() => navigate(`/annotate/${pr.id}`)}
                  className="border-b border-gray-800/50 hover:bg-gray-800/30 cursor-pointer transition-colors"
                >
                  <td className="px-4 py-3 text-gray-300 font-mono text-xs">{pr.repo}</td>
                  <td className="px-4 py-3 text-gray-400">#{pr.pr_number}</td>
                  <td className="px-4 py-3 text-white">{pr.title}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${
                        STATUS_COLORS[pr.status] || "text-gray-400"
                      }`}
                    >
                      {pr.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-400">{pr.annotation_count}</td>
                  <td className="px-4 py-3 text-gray-500">
                    {new Date(pr.fetched_at).toLocaleDateString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="flex items-center justify-between mt-4">
        <button
          onClick={() => setPage((p) => Math.max(1, p - 1))}
          disabled={page === 1}
          className="text-sm text-gray-400 hover:text-white disabled:opacity-30 disabled:hover:text-gray-400 transition-colors"
        >
          Previous
        </button>
        <span className="text-sm text-gray-500">Page {page}</span>
        <button
          onClick={() => setPage((p) => p + 1)}
          disabled={prs.length < 20}
          className="text-sm text-gray-400 hover:text-white disabled:opacity-30 disabled:hover:text-gray-400 transition-colors"
        >
          Next
        </button>
      </div>
    </div>
  );
}
