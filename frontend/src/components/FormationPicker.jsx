// Wybór formacji pogrupowany według liczby obrońców (pierwsza cyfra nazwy) – łatwiej wybrać z 14.
// Używany w Budowaniu składu i Taktyce.
const GROUPS = [["4", "Czwórka z tyłu"], ["3", "Trójka z tyłu"], ["5", "Piątka z tyłu"]];

export default function FormationPicker({ formations, value, onChange }) {
  return GROUPS.map(([digit, label]) => {
    const items = (formations || []).filter((formation) => formation.formation_name.startsWith(digit));
    if (items.length === 0) return null;
    return (
      <div key={label} className="formation-group">
        <small>{label}</small>
        <div className="formation-grid">
          {items.map((formation) => (
            <button key={formation.formation_name} type="button" title={formation.description}
                    className={`formation-chip ${formation.formation_name === value ? "is-active" : ""}`}
                    onClick={() => onChange(formation.formation_name)}>
              {formation.formation_name}
            </button>
          ))}
        </div>
      </div>
    );
  });
}
