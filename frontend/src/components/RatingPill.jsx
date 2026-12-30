import { ratingColor } from "./PlayerAvatar.jsx";

// Ocena 0–100 w kolorowej „plakietce” (kolor zależy od wysokości oceny).
export default function RatingPill({ rating }) {
  if (rating === null || rating === undefined) return <span className="faint">–</span>;
  return <span className="rating-pill" style={{ background: ratingColor(rating) }}>{Math.round(rating)}</span>;
}
