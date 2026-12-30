// „Werdykt skauta” – krótki opis zawodnika z gotowych percentyli modelu oceny (rozdział 3.4.2).
// Nic tu nie liczymy od nowa: tylko sortujemy kryteria z API i układamy z nich zdanie.
// Mocne strony = percentyl 75+, słabe = poniżej 35 (te same progi co kolory złoto / brąz / czerwień).
const STRONG = 75;
const WEAK = 35;

const shortLabel = (item) => item.label.replace(" / 90", "");

export function sortedCriteria(explanation = []) {
  return explanation.filter((item) => !item.is_adjustment && item.percentile != null)
    .sort((first, second) => second.percentile - first.percentile);
}

export function playerSummary(explanation = []) {
  const criteria = sortedCriteria(explanation);
  const strengths = criteria.filter((item) => item.percentile >= STRONG).slice(0, 3);
  const weaknesses = criteria.filter((item) => item.percentile < WEAK).reverse().slice(0, 2);
  return { criteria, strengths, weaknesses, verdict: verdictText(strengths, weaknesses, criteria) };
}

function verdictText(strengths, weaknesses, criteria) {
  if (criteria.length === 0) return null;
  const names = (items) => items.map((item) => shortLabel(item).toLowerCase()).join(", ");
  const parts = [];
  if (strengths.length > 0) parts.push(`Najmocniejszy: ${names(strengths)}`);
  else parts.push(`Bez wyraźnej mocnej strony – najlepiej: ${shortLabel(criteria[0]).toLowerCase()} (${Math.round(criteria[0].percentile)})`);
  if (weaknesses.length > 0) parts.push(`do poprawy: ${names(weaknesses)}`);
  else parts.push("bez wyraźnych słabych stron");
  return `${parts.join("; ")}.`;
}

export { shortLabel };
