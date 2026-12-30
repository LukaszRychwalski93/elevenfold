// Pierścień z wartością 0–100 (jak w projekcie: „ocena XI”). Wypełnia się płynnie przy zmianie.
export default function ScoreRing({ value, label, size = 140, stroke = 12 }) {
  const radius = size / 2 - stroke;
  const circumference = 2 * Math.PI * radius;
  const safe = Math.max(0, Math.min(100, value || 0));
  return (
    <div className="ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <defs><linearGradient id="ring-gradient" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="var(--blue)" /><stop offset="1" stopColor="var(--green)" /></linearGradient></defs>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--line)" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="url(#ring-gradient)" strokeWidth={stroke} strokeLinecap="round"
                strokeDasharray={circumference} strokeDashoffset={circumference * (1 - safe / 100)}
                style={{ transition: "stroke-dashoffset 1s cubic-bezier(.2,.8,.2,1)" }} />
      </svg>
      <div className="ring-value"><div><b>{value === null || value === undefined ? "–" : value.toFixed(1).replace(".", ",")}</b><small>{label}</small></div></div>
    </div>
  );
}
