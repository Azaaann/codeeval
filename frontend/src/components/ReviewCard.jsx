const POSITION_LABELS = ["A", "B", "C", "D", "E"];

export default function ReviewCard({ review, isSelected, onSelect, index }) {
  const label = POSITION_LABELS[index] || String(index + 1);

  return (
    <div
      className={`border rounded-xl p-4 transition-colors ${
        isSelected
          ? "border-blue-500 bg-blue-950/20"
          : "border-gray-800 bg-gray-900 hover:border-gray-700"
      }`}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center justify-center w-7 h-7 rounded-md text-xs font-bold ${
              isSelected ? "bg-blue-600 text-white" : "bg-gray-800 text-gray-400"
            }`}
          >
            {label}
          </span>
          <span className="text-sm text-gray-400">{review.model}</span>
        </div>
        <button
          onClick={onSelect}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
            isSelected
              ? "bg-blue-600 text-white"
              : "bg-gray-800 text-gray-300 hover:bg-gray-700"
          }`}
        >
          {isSelected ? "Preferred" : "Prefer this"}
        </button>
      </div>

      <div className="text-sm text-gray-300 whitespace-pre-wrap leading-relaxed max-h-[400px] overflow-y-auto font-mono">
        {review.content}
      </div>

      <div className="mt-3 flex items-center gap-3 text-xs text-gray-600">
        <span>{review.token_count} tokens</span>
      </div>
    </div>
  );
}
