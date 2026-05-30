export function StatusPill({ value }: { value: string | null | undefined }) {
  const text = value || "NONE";
  const tone =
    text.includes("STOP") || text.includes("ERROR")
      ? "border-berry bg-red-50 text-berry"
      : text.includes("PROFIT") || text === "OPEN"
        ? "border-pine bg-emerald-50 text-pine"
        : text.includes("DELTA") || text.includes("EXPIRATION")
          ? "border-amber bg-yellow-50 text-amber"
          : "border-line bg-panel text-slate-700";

  return <span className={`inline-flex rounded-md border px-2 py-1 text-xs font-semibold ${tone}`}>{text}</span>;
}

