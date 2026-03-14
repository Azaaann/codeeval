export default function StatsBar({ stats }) {
  if (!stats || stats.length === 0) return null;

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {stats.map((stat) => (
        <div
          key={stat.label}
          className="bg-gray-900 border border-gray-800 rounded-xl p-4"
        >
          <div className="text-sm text-gray-500 mb-1">{stat.label}</div>
          <div className={`text-2xl font-bold ${stat.color || "text-white"}`}>
            {stat.value}
          </div>
        </div>
      ))}
    </div>
  );
}
