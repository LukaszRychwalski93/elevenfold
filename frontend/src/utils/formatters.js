// Formatowanie liczb i dat do wyświetlenia (polski zapis).

const numberFormat = new Intl.NumberFormat("pl-PL");

export function formatNumber(value, digits = 0) {
  if (value === null || value === undefined) return "–";
  return Number(value).toLocaleString("pl-PL", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

// 85 000 000 -> "85 mln €", 750 000 -> "750 tys. €"
export function formatMoney(valueEur) {
  if (valueEur === null || valueEur === undefined) return "–";
  if (valueEur === 0) return "0 €";
  if (valueEur >= 1_000_000) {
    const millions = valueEur / 1_000_000;
    return `${millions.toLocaleString("pl-PL", { maximumFractionDigits: millions < 10 ? 1 : 0 })} mln €`;
  }
  return `${numberFormat.format(Math.round(valueEur / 1000))} tys. €`;
}

export function formatDate(isoDate) {
  if (!isoDate) return "–";
  return new Date(isoDate).toLocaleDateString("pl-PL");
}

// Wartość na 90 minut (statystyki liczymy, nie przechowujemy w bazie)
export function perNinety(value, minutes) {
  if (value === null || value === undefined || !minutes) return null;
  return (value / minutes) * 90;
}
