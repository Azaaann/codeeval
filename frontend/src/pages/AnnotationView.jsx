import { useState, useEffect, useRef, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getPR, getNextPR, createAnnotation } from "../api/client";
import DiffViewer from "../components/DiffViewer";
import ReviewCard from "../components/ReviewCard";

export default function AnnotationView() {
  const { prId } = useParams();
  const navigate = useNavigate();
  const [pr, setPr] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [preferredId, setPreferredId] = useState(null);
  const [bothBad, setBothBad] = useState(false);
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [toast, setToast] = useState("");
  const timerRef = useRef(0);
  const intervalRef = useRef(null);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    setLoading(true);
    setPreferredId(null);
    setBothBad(false);
    setNotes("");
    setError("");
    timerRef.current = 0;
    setElapsed(0);

    getPR(prId)
      .then((res) => {
        setPr(res.data);
        intervalRef.current = setInterval(() => {
          timerRef.current += 1;
          setElapsed((e) => e + 1);
        }, 1000);
      })
      .catch((err) => setError(err.response?.data?.detail || "Failed to load PR"))
      .finally(() => setLoading(false));

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [prId]);

  function handleSelectPreferred(reviewId) {
    if (bothBad) return;
    setPreferredId(reviewId === preferredId ? null : reviewId);
  }

  function handleBothBad(checked) {
    setBothBad(checked);
    if (checked) setPreferredId(null);
  }

  const canSubmit = (preferredId || bothBad) && !submitting;

  const handleSubmit = useCallback(async () => {
    if (!canSubmit) return;
    setSubmitting(true);

    const reviews = pr.reviews.sort((a, b) => a.position - b.position);
    let rejectedId = null;
    if (preferredId && reviews.length >= 2) {
      const rejected = reviews.find((r) => r.id !== preferredId);
      if (rejected) rejectedId = rejected.id;
    }

    try {
      await createAnnotation({
        pr_id: prId,
        preferred_id: bothBad ? null : preferredId,
        rejected_id: bothBad ? null : rejectedId,
        both_bad: bothBad,
        notes: notes || null,
        time_spent_sec: timerRef.current,
      });

      setToast("Annotation saved");
      setTimeout(() => setToast(""), 2000);

      const nextRes = await getNextPR();
      if (nextRes.data && nextRes.data.id) {
        navigate(`/annotate/${nextRes.data.id}`, { replace: true });
      } else {
        navigate("/", { replace: true });
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to save annotation");
    } finally {
      setSubmitting(false);
    }
  }, [canSubmit, pr, preferredId, bothBad, notes, prId, navigate]);

  useEffect(() => {
    function handleKeyDown(e) {
      if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
      if (!pr?.reviews) return;

      const sorted = [...pr.reviews].sort((a, b) => a.position - b.position);

      if (e.key === "1" && sorted[0]) {
        handleSelectPreferred(sorted[0].id);
      } else if (e.key === "2" && sorted[1]) {
        handleSelectPreferred(sorted[1].id);
      } else if (e.key === "b" || e.key === "B") {
        handleBothBad(!bothBad);
      } else if (e.key === "Enter") {
        handleSubmit();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [pr, preferredId, bothBad, handleSubmit]);

  function formatTime(sec) {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${s.toString().padStart(2, "0")}`;
  }

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-10 text-gray-500">Loading PR...</div>
    );
  }

  if (error && !pr) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-10">
        <div className="bg-red-900/30 border border-red-800 text-red-400 px-4 py-3 rounded-lg">
          {error}
        </div>
      </div>
    );
  }

  if (!pr) return null;

  const reviews = [...pr.reviews].sort((a, b) => a.position - b.position);

  return (
    <div className="h-[calc(100vh-3.5rem)] flex flex-col">
      {toast && (
        <div className="fixed top-4 right-4 z-50 bg-green-900/90 border border-green-700 text-green-300 px-4 py-2 rounded-lg text-sm">
          {toast}
        </div>
      )}

      <div className="bg-gray-900 border-b border-gray-800 px-4 py-3">
        <div className="max-w-full mx-auto flex items-center justify-between">
          <div className="flex items-center gap-4 min-w-0">
            <h1 className="text-white font-semibold truncate">{pr.title}</h1>
            <span className="text-gray-500 text-sm shrink-0">
              {pr.repo} #{pr.pr_number}
            </span>
          </div>
          <div className="flex items-center gap-4 shrink-0">
            <div className="text-sm text-gray-500">
              {pr.author} &middot; {pr.base_branch} &larr; {pr.head_branch}
            </div>
            <div className="text-sm font-mono text-gray-400 bg-gray-800 px-2 py-1 rounded">
              {formatTime(elapsed)}
            </div>
          </div>
        </div>
      </div>

      <div className="flex-1 flex min-h-0">
        <div className="w-[45%] border-r border-gray-800 overflow-y-auto p-4">
          <div className="flex items-center gap-3 mb-4 text-xs text-gray-500">
            <span>{pr.files_changed} files changed</span>
            <span className="text-green-500">+{pr.additions}</span>
            <span className="text-red-500">-{pr.deletions}</span>
          </div>
          <DiffViewer diff={pr.diff} />
        </div>

        <div className="w-[55%] overflow-y-auto p-4 flex flex-col gap-4">
          {reviews.map((review, idx) => (
            <ReviewCard
              key={review.id}
              review={review}
              index={idx}
              isSelected={preferredId === review.id}
              onSelect={() => handleSelectPreferred(review.id)}
            />
          ))}

          <div className="border border-gray-800 rounded-xl p-4 bg-gray-900">
            <label className="flex items-center gap-2 cursor-pointer mb-4">
              <input
                type="checkbox"
                checked={bothBad}
                onChange={(e) => handleBothBad(e.target.checked)}
                className="w-4 h-4 rounded bg-gray-800 border-gray-600 text-red-500 focus:ring-red-500 focus:ring-offset-0 cursor-pointer"
              />
              <span className="text-sm text-gray-300">Both reviews are bad</span>
            </label>

            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Notes (optional)"
              rows={3}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-300 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500"
            />

            {error && (
              <div className="mt-3 text-red-400 text-sm">{error}</div>
            )}

            <div className="flex items-center justify-between mt-4">
              <div className="text-xs text-gray-600">
                Shortcuts: 1/2 = prefer, B = both bad, Enter = submit
              </div>
              <button
                onClick={handleSubmit}
                disabled={!canSubmit}
                className="bg-blue-600 hover:bg-blue-700 disabled:opacity-40 disabled:hover:bg-blue-600 text-white font-medium py-2 px-6 rounded-lg text-sm transition-colors"
              >
                {submitting ? "Saving..." : "Submit Annotation"}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
