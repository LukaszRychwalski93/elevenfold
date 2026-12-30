// Wykres historii wartości rynkowej zawodnika (prosty SVG, bez dodatkowych bibliotek).
import { formatDate, formatMoney } from "../utils/formatters.js";

const WIDTH = 640;
const HEIGHT = 180;
const PADDING = { top: 12, right: 12, bottom: 24, left: 64 };

export default function MarketValueChart({ points }) {
  if (points.length < 2) return <p className="muted small">Za mało wycen, by narysować wykres.</p>;

  const times = points.map((point) => new Date(point.valuation_date).getTime());
  const values = points.map((point) => point.market_value_eur);
  const minTime = Math.min(...times);
  const maxTime = Math.max(...times);
  const maxValue = Math.max(...values);
  const x = (time) => PADDING.left + ((time - minTime) / (maxTime - minTime || 1)) * (WIDTH - PADDING.left - PADDING.right);
  const y = (value) => HEIGHT - PADDING.bottom - (value / maxValue) * (HEIGHT - PADDING.top - PADDING.bottom);

  const line = points.map((point, index) => `${index ? "L" : "M"}${x(times[index])},${y(point.market_value_eur)}`).join(" ");
  const area = `${line} L${x(maxTime)},${y(0)} L${x(minTime)},${y(0)} Z`;
  const gridValues = [0, maxValue / 2, maxValue];

  return (
    <svg className="value-chart" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img"
         aria-label={`Wartość rynkowa od ${formatDate(points[0].valuation_date)} do ${formatDate(points.at(-1).valuation_date)}, najwyżej ${formatMoney(maxValue)}`}>
      {gridValues.map((value) => (
        <g key={value}>
          <line className="grid-line" x1={PADDING.left} x2={WIDTH - PADDING.right} y1={y(value)} y2={y(value)} />
          <text x={PADDING.left - 8} y={y(value) + 4} textAnchor="end">{formatMoney(value)}</text>
        </g>
      ))}
      <path className="area" d={area} />
      <path className="line" d={line} />
      <text x={PADDING.left} y={HEIGHT - 6}>{new Date(minTime).getFullYear()}</text>
      <text x={WIDTH - PADDING.right} y={HEIGHT - 6} textAnchor="end">{new Date(maxTime).getFullYear()}</text>
    </svg>
  );
}
