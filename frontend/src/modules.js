// Lista modułów aplikacji – jedno miejsce, z którego korzysta menu boczne (ikona, grupa, nazwa).
// Ikony: biblioteka lucide-react (zgoda autora 27.12.2026).
import {
  ArrowLeftRight, ClipboardList, Cpu, FolderKanban, LayoutDashboard, Newspaper, Shirt, Users,
} from "lucide-react";

// Grupy w menu – jak działy w klubie: codzienność, skauting, drużyna, analiza
export const MODULE_GROUPS = [
  { key: "club", label: "Klub" },
  { key: "scouting", label: "Skauting" },
  { key: "team", label: "Drużyna" },
  { key: "analysis", label: "Analiza" },
];

export const MODULES = [
  { key: "dashboard", group: "club", path: "/", label: "Gabinet", icon: LayoutDashboard, ready: true },
  { key: "news", group: "club", path: "/news", label: "News", icon: Newspaper, ready: true,
    description: "Codzienne informacje klubu: najsłabsze punkty składu, ważne zmiany, podpowiedzi." },
  { key: "player-database", group: "scouting", path: "/players", label: "Baza zawodników", icon: Users, ready: true },
  { key: "player-comparison", group: "scouting", path: "/comparison", label: "Porównywarka", icon: ArrowLeftRight, ready: true,
    description: "Zestawienie kilku zawodników tej samej roli – statystyki na 90 minut i percentyle." },
  { key: "squad-builder", group: "team", path: "/squad", label: "Budowanie składu", icon: Shirt, ready: true,
    description: "Dobór zawodników do drużyny z kontrolą budżetu i liczby transferów." },
  { key: "tactics", group: "team", path: "/tactics", label: "Taktyka", icon: ClipboardList, ready: true,
    description: "Formacja i wymagania pozycyjne – na boisku 2D." },
  { key: "optimization", group: "analysis", path: "/optimization", label: "Optymalizacja", icon: Cpu, ready: true,
    description: "Rekomendacje algorytmów (programowanie całkowitoliczbowe, metaheurystyki). Po zatwierdzeniu modelu oceny (rozdział 3.4)." },
  { key: "scenarios", group: "analysis", path: "/scenarios", label: "Scenariusze", icon: FolderKanban, ready: true,
    description: "Zapisane warianty transferowe i ich porównanie." },
];
// Profil zawodnika nie ma pozycji w menu – otwiera się z Bazy zawodników (/players/:playerId).
