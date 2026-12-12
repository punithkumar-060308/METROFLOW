export default function StatCard({ label, value, subtext, accent = "emerald" }) {
  const accentClasses = {
    emerald: "text-emerald-600 border-slate-200",
    sky: "text-sky-600 border-slate-200",
    amber: "text-amber-600 border-slate-200",
    rose: "text-rose-600 border-slate-200",
  };
  return (
    <div className={`rounded-xl border bg-white p-4 shadow-xs ${accentClasses[accent] || "border-slate-200"}`}>
      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{label}</p>
      <p className={`text-2xl font-bold mt-1 ${accentClasses[accent]?.split(" ")[0] || "text-slate-900"}`}>
        {value}
      </p>
      {subtext && <p className="text-xs text-slate-500 mt-1">{subtext}</p>}
    </div>
  );
}
