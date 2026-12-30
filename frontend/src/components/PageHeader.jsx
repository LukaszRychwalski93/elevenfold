// Nagłówek ekranu: mały znacznik (np. moduł), tytuł, opis i miejsce na przyciski po prawej.
export default function PageHeader({ tag, title, description, children }) {
  return (
    <div className="view-head">
      <div>
        {tag && <div className="chapter-tag">{tag}</div>}
        <h1>{title}</h1>
        {description && <p className="muted">{description}</p>}
      </div>
      {children}
    </div>
  );
}
