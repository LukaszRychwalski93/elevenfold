// „Mapa algorytmów” (28.12.2026): każda metoda to punkt – w poziomie czas działania (skala logarytmiczna),
// w pionie % najlepszego wyniku. Od razu widać kompromis jakość ↔ czas (pytanie badawcze 2, hipoteza H2).
// Liczby z API optymalizacji; tu tylko rozmieszczenie punktów na wykresie. Kliknięcie punktu wybiera metodę.
import { formatNumber } from "../utils/formatters.js";

const WIDTH = 640;
const HEIGHT = 340;
const Y_TOP = 101.5;   // mały zapas nad 100%, żeby punkty i podpisy nie dotykały krawędzi
const MARGIN = { top: 18, right: 24, bottom: 46, left: 52 };
const KIND_COLOR = { "dokładna": "var(--coral)", optymalizacyjna: "var(--tier-gold)", bazowa: "var(--ink-soft)" };

export const SHORT_NAME = {
  integer_programming: "Całkowitoliczbowe", greedy: "Zachłanny", genetic_algorithm: "Genetyczny",
  simulated_annealing: "Wyżarzanie", random_selection: "Losowy", rating_ranking: "Ranking ocen", value_ratio: "Ocena / cena",
};

export function formatTime(seconds) {
  if (seconds === null || seconds === undefined) return "–";
  return seconds < 0.01 ? `${formatNumber(seconds * 1000, 1)} ms` : `${formatNumber(seconds, 2)} s`;
}

export default function MethodChart({ points, selectedMethod, onSelect, kindOf }) {
  // oś X: czas w ms, logarytmicznie, z zapasem pół dekady z każdej strony
  const times = points.map((point) => Math.max(point.runtime_seconds * 1000, 0.1));
  const minLog = Math.floor(Math.log10(Math.min(...times)) - 0.3);
  const maxLog = Math.ceil(Math.log10(Math.max(...times)) + 0.3);
  // oś Y: od pełnej dziesiątki poniżej najsłabszej metody do 100%
  const minShare = Math.min(100, Math.floor(Math.min(...points.map((point) => point.share)) / 10) * 10);
  const yMin = Math.max(0, Math.min(minShare, 90));
  const plotWidth = WIDTH - MARGIN.left - MARGIN.right;
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const x = (milliseconds) => MARGIN.left + ((Math.log10(Math.max(milliseconds, 0.1)) - minLog) / (maxLog - minLog)) * plotWidth;
  const y = (share) => MARGIN.top + (1 - (share - yMin) / (Y_TOP - yMin)) * plotHeight;

  const xTicks = [];
  for (let power = minLog; power <= maxLog; power += 1) xTicks.push(10 ** power);
  const yTicks = [];
  for (let value = yMin; value <= 100; value += yMin >= 80 ? 5 : 10) yTicks.push(value);

  // rozmieszczanie podpisów: dla każdego punktu próbujemy kolejno prawo, lewo, dół, górę i bierzemy pierwsze
  // miejsce, które nie zachodzi na inne punkty ani na już postawione podpisy (szerokość tekstu – w przybliżeniu)
  const placed = points.map((point) => ({ ...point, px: x(point.runtime_seconds * 1000), py: y(point.share) }));
  const boxes = [];
  const overlaps = (box) => boxes.some((other) => box.x1 < other.x2 && box.x2 > other.x1 && box.y1 < other.y2 && box.y2 > other.y1)
    || placed.some((point) => point.px > box.x1 - 9 && point.px < box.x2 + 9 && point.py > box.y1 - 9 && point.py < box.y2 + 9);
  const labels = placed.map((point) => {
    const width = (SHORT_NAME[point.method] || point.label).length * 6.6;
    const candidates = [
      { dx: 13, dy: 4, anchor: "start" }, { dx: -13, dy: 4, anchor: "end" },
      { dx: 0, dy: 24, anchor: "middle" }, { dx: 0, dy: -15, anchor: "middle" },
      { dx: 13, dy: 22, anchor: "start" }, { dx: -13, dy: 22, anchor: "end" },
    ];
    const boxOf = (candidate) => {
      const left = candidate.anchor === "start" ? point.px + candidate.dx : candidate.anchor === "end" ? point.px + candidate.dx - width : point.px - width / 2;
      return { x1: left, x2: left + width, y1: point.py + candidate.dy - 11, y2: point.py + candidate.dy + 3 };
    };
    const fits = (box) => box.x1 >= MARGIN.left && box.x2 <= WIDTH - 4 && box.y1 >= 2 && box.y2 <= HEIGHT - MARGIN.bottom;
    const chosen = candidates.find((candidate) => fits(boxOf(candidate)) && !overlaps(boxOf(candidate))) || candidates[0];
    boxes.push(boxOf(chosen));
    return chosen;
  });
  const zoneTop = y(100);
  const zoneBottom = y(Math.max(98, yMin));

  return (
    <svg className="method-chart" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img"
         aria-label={`Mapa algorytmów: ${points.map((point) => `${SHORT_NAME[point.method] || point.label} ${formatNumber(point.share, 1)}% w ${formatTime(point.runtime_seconds)}`).join("; ")}`}>
      <rect x={MARGIN.left} y={zoneTop} width={plotWidth} height={zoneBottom - zoneTop} className="method-chart-zone" />
      {yTicks.map((value) => (
        <g key={`y${value}`}>
          <line x1={MARGIN.left} x2={WIDTH - MARGIN.right} y1={y(value)} y2={y(value)} className="method-chart-grid" />
          <text x={MARGIN.left - 8} y={y(value) + 4} textAnchor="end" className="method-chart-tick">{value}%</text>
        </g>
      ))}
      {xTicks.map((value) => (
        <text key={`x${value}`} x={x(value)} y={HEIGHT - MARGIN.bottom + 18} textAnchor="middle" className="method-chart-tick">
          {value >= 1000 ? `${formatNumber(value / 1000)} s` : `${formatNumber(value, value < 1 ? 1 : 0)} ms`}</text>
      ))}
      <text x={MARGIN.left + plotWidth / 2} y={HEIGHT - 8} textAnchor="middle" className="method-chart-axis">czas działania → (szybciej po lewej)</text>
      <text x={14} y={MARGIN.top + plotHeight / 2} textAnchor="middle" className="method-chart-axis"
            transform={`rotate(-90 14 ${MARGIN.top + plotHeight / 2})`}>jakość: % najlepszego wyniku</text>
      {placed.map((point, index) => {
        const color = point.is_feasible ? KIND_COLOR[kindOf(point.method)] || "var(--ink-soft)" : "var(--red)";
        const selected = point.method === selectedMethod;
        const label = labels[index];
        return (
          <g key={point.method} className={`method-chart-point ${selected ? "is-selected" : ""}`} role="button" tabIndex={0}
             aria-pressed={selected} aria-label={`${point.label}: ${formatNumber(point.share, 1)}%, ${formatTime(point.runtime_seconds)}`}
             onClick={() => onSelect(point.method)}
             onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(point.method); } }}>
            <title>{`${point.label}\n${formatNumber(point.share, 1)}% najlepszego wyniku · ${formatTime(point.runtime_seconds)}`}</title>
            <circle cx={point.px} cy={point.py} r={18} className="method-chart-hit" />
            {selected && <circle cx={point.px} cy={point.py} r={13} className="method-chart-halo" style={{ stroke: color }} />}
            <circle cx={point.px} cy={point.py} r={8} style={{ fill: color }} className="method-chart-dot" />
            <text x={point.px + label.dx} y={point.py + label.dy} textAnchor={label.anchor} className="method-chart-label">
              {SHORT_NAME[point.method] || point.label}</text>
          </g>
        );
      })}
    </svg>
  );
}
