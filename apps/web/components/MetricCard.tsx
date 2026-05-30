export function MetricCard({ label, value, tone = "neutral" }: { label: string; value: string; tone?: "neutral" | "good" | "warn" | "bad" }) {
  const toneClass = {
    neutral: "text-ink",
    good: "text-pine",
    warn: "text-amber",
    bad: "text-berry"
  }[tone];

  return (
    <section className="rounded-md border border-line bg-white p-4 shadow-soft">
      <div className="text-sm text-slate-600">{label}</div>
      <div className={`mt-2 text-2xl font-semibold ${toneClass}`}>{value}</div>
    </section>
  );
}

