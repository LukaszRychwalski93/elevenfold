"""Problem uzupełnienia składu (model z rozdziału 3.4.3) – wspólne wejście i wyjście wszystkich metod.

Wejście (SquadProblem): pozycje formacji, zawodnicy (własni i z rynku) z oceną i kosztem,
budżet, limit transferów oraz (rozszerzenie z 9.12.2026, domyślnie wyłączone):
- limit sprzedaży: klub może sprzedać do `max_sales` własnych zawodników SPOZA składu, a przychód
  (typowa cena sprzedaży) powiększa budżet,
- limit wieku: najwyżej `max_older_players` zawodników w wieku ≥ `older_age` w składzie.
Przy domyślnych wartościach (0 sprzedaży, brak limitu wieku) model jest dokładnie taki jak wcześniej.

Sprzedaż a metody: dla ustalonego składu najlepiej sprzedać najdroższych własnych zawodników spoza
składu (sprzedaż tylko dodaje pieniędzy, nie zmienia celu). Dlatego evaluate_assignment wybiera
sprzedaże sama – każda metoda (także heurystyki) rozwiązuje wtedy dokładnie ten sam model co solver. Wyjście (SquadSolution): kto gra na której pozycji, wartość celu,
koszt, liczba transferów, czy spełnia ograniczenia, czas i liczba sprawdzonych wariantów.

Funkcja `evaluate_assignment` jest JEDYNYM miejscem, które liczy wartość celu i sprawdza
ograniczenia – używają jej wszystkie metody, więc porównanie jest uczciwe.
"""
from dataclasses import dataclass, field

from app.core.position_suitability import position_suitability


@dataclass(frozen=True)
class Slot:
    """Pozycja w formacji (np. lewy obrońca)."""
    slot_number: int
    role_code: str          # rola do porównań wymagana na pozycji (np. LW także dla LM)
    label: str


@dataclass(frozen=True)
class Candidate:
    """Zawodnik, którego można wystawić: własny (koszt 0) albo z rynku (koszt = wycena)."""
    player_id: int
    full_name: str
    role_code: str          # rola do porównań zawodnika
    rating: float           # ocena 0–100 (model oceny, 3.4.2)
    cost_eur: int           # 0 dla zawodnika klubu
    is_own_player: bool
    club_name: str = ""
    age: int | None = None
    valuation_eur: int = 0  # wycena Transfermarkt (cost_eur może być inny – np. scenariusz pesymistyczny)
    sale_value_eur: int = 0  # przychód ze sprzedaży (tylko własni zawodnicy; 0 = nie do sprzedania)


@dataclass
class SquadProblem:
    slots: list[Slot]
    candidates: list[Candidate]
    budget_eur: int
    max_signings: int
    description: str = ""
    max_sales: int = 0                    # ilu własnych zawodników spoza składu można sprzedać
    max_older_players: int | None = None  # limit zawodników w wieku ≥ older_age (None = bez limitu)
    older_age: int = 30
    # obliczane automatycznie: score[s][p] = przydatność × ocena; eligible[s] = kto może grać na pozycji s
    score: list[list[float]] = field(init=False, repr=False)
    eligible: list[list[int]] = field(init=False, repr=False)

    def __post_init__(self):
        self.score = [[position_suitability(candidate.role_code, slot.role_code) * candidate.rating
                       for candidate in self.candidates] for slot in self.slots]
        self.eligible = [[index for index, value in enumerate(row) if value > 0] for row in self.score]
        # kandydaci do sprzedaży od najdroższego; „starsi” – do limitu wieku
        self.sale_order = sorted((index for index, candidate in enumerate(self.candidates)
                                  if candidate.is_own_player and candidate.sale_value_eur > 0),
                                 key=lambda index: -self.candidates[index].sale_value_eur) if self.max_sales else []
        self.is_older = [self.max_older_players is not None and candidate.age is not None
                         and candidate.age >= self.older_age for candidate in self.candidates]
        empty = [slot.label for slot, players in zip(self.slots, self.eligible) if not players]
        if empty:
            raise ValueError(f"Nikt nie może zagrać na pozycjach: {empty}")

    def sales_for(self, used: set[int]) -> list[int]:
        """Najlepsze sprzedaże przy danym składzie: najdrożsi własni zawodnicy spoza składu (max `max_sales`)."""
        sold = []
        for index in self.sale_order:
            if len(sold) == self.max_sales:
                break
            if index not in used:
                sold.append(index)
        return sold

    def sale_revenue(self, used: set[int]) -> int:
        return sum(self.candidates[index].sale_value_eur for index in self.sales_for(used))

    @property
    def size(self) -> int:
        """Rozmiar zadania: liczba zmiennych decyzyjnych x_{p,s} (pary zawodnik–pozycja dopuszczalne)."""
        return sum(len(players) for players in self.eligible)


@dataclass
class Evaluation:
    objective: float            # suma (przydatność × ocena) wystawionych zawodników
    total_cost_eur: int
    signings: int
    violations: dict[str, float]  # naruszenia ograniczeń (puste = skład dopuszczalny)
    sale_revenue_eur: int = 0
    sold: list[int] = field(default_factory=list)

    @property
    def is_feasible(self) -> bool:
        return not self.violations

    def penalized_objective(self, penalty: float) -> float:
        """Wartość celu z karą za naruszenia – używana przez metaheurystyki."""
        return self.objective - penalty * sum(self.violations.values())


def evaluate_assignment(problem: SquadProblem, assignment: list[int | None]) -> Evaluation:
    """Wartość celu i naruszenia ograniczeń dla przydziału: assignment[s] = indeks zawodnika albo None."""
    violations: dict[str, float] = {}
    objective = 0.0
    total_cost = 0
    signings = 0
    used = set()
    duplicates = 0
    empty = 0
    not_allowed = 0
    older = 0
    for slot_index, player_index in enumerate(assignment):
        if player_index is None:
            empty += 1
            continue
        if player_index in used:
            duplicates += 1
            continue
        used.add(player_index)
        value = problem.score[slot_index][player_index]
        if value <= 0:
            not_allowed += 1
        if problem.is_older[player_index]:
            older += 1
        objective += value
        candidate = problem.candidates[player_index]
        if not candidate.is_own_player:
            total_cost += candidate.cost_eur
            signings += 1
    if empty:
        violations["empty_slots"] = empty                     # ogr. 1: każda pozycja obsadzona
    if duplicates:
        violations["duplicate_players"] = duplicates          # ogr. 2: zawodnik najwyżej raz
    sold = problem.sales_for(used) if problem.max_sales else []
    revenue = sum(problem.candidates[index].sale_value_eur for index in sold)
    if total_cost > problem.budget_eur + revenue:             # ogr. 3: budżet + sprzedaż (w mln € ponad limit)
        violations["budget_exceeded"] = (total_cost - problem.budget_eur - revenue) / 1_000_000
    if signings > problem.max_signings:
        violations["too_many_signings"] = signings - problem.max_signings  # ogr. 4: limit transferów
    if not_allowed:
        violations["position_not_allowed"] = not_allowed      # ogr. 5: tylko dopuszczalne pozycje
    if problem.max_older_players is not None and older > problem.max_older_players:
        violations["too_many_older_players"] = older - problem.max_older_players  # ogr. 6: limit wieku
    # w wyniku pokazujemy tylko potrzebne sprzedaże: od najdroższego, aż zakupy zmieszczą się w budżecie
    needed, income = [], 0
    for index in sold:
        if total_cost <= problem.budget_eur + income:
            break
        needed.append(index)
        income += problem.candidates[index].sale_value_eur
    sold, revenue = needed, income
    return Evaluation(round(objective, 4), total_cost, signings, violations, revenue, sold)


@dataclass
class SquadSolution:
    """Wynik metody – ten sam format dla wszystkich metod."""
    method: str
    assignment: list[int | None]
    objective: float
    total_cost_eur: int
    signings: int
    is_feasible: bool
    violations: dict[str, float]
    runtime_seconds: float
    evaluated_variants: int | None   # ile składów sprawdzono (None – solver, nie liczy w tej jednostce)
    status: str                      # completed / time_limit / failed / no_feasible_solution
    parameters: dict = field(default_factory=dict)
    details: dict = field(default_factory=dict)   # np. górne ograniczenie z relaksacji, historia wartości celu
    sale_revenue_eur: int = 0
    sold: list[int] = field(default_factory=list)  # indeksy sprzedanych własnych zawodników

    def sales(self, problem: SquadProblem) -> list[dict]:
        return [{"player_id": problem.candidates[index].player_id, "player": problem.candidates[index].full_name,
                 "role": problem.candidates[index].role_code, "age": problem.candidates[index].age,
                 "valuation_eur": problem.candidates[index].valuation_eur,
                 "sale_value_eur": problem.candidates[index].sale_value_eur} for index in self.sold]

    def lineup(self, problem: SquadProblem) -> list[dict]:
        """Skład czytelny dla człowieka: pozycja, zawodnik, ocena, przydatność, koszt."""
        rows = []
        for slot_index, (slot, player_index) in enumerate(zip(problem.slots, self.assignment)):
            if player_index is None:
                rows.append({"slot": slot.label, "player": None})
                continue
            candidate = problem.candidates[player_index]
            rows.append({
                "slot": slot.label, "slot_role": slot.role_code,
                "player_id": candidate.player_id, "player": candidate.full_name, "player_role": candidate.role_code,
                "club": candidate.club_name, "rating": candidate.rating,
                "suitability": round(problem.score[slot_index][player_index] / candidate.rating, 2)
                if candidate.rating else 0.0,
                "is_signing": not candidate.is_own_player, "cost_eur": candidate.cost_eur,
                "valuation_eur": candidate.valuation_eur, "age": candidate.age,
            })
        return rows


def make_solution(problem: SquadProblem, method: str, assignment: list[int | None], runtime_seconds: float,
                  evaluated_variants: int | None, status: str = "completed", parameters: dict | None = None,
                  details: dict | None = None) -> SquadSolution:
    """Tworzy wynik, licząc wartość celu i ograniczenia zawsze tą samą funkcją."""
    evaluation = evaluate_assignment(problem, assignment)
    if status == "completed" and not evaluation.is_feasible:
        status = "no_feasible_solution"
    return SquadSolution(
        method=method, assignment=list(assignment), objective=evaluation.objective,
        total_cost_eur=evaluation.total_cost_eur, signings=evaluation.signings,
        is_feasible=evaluation.is_feasible, violations=evaluation.violations,
        runtime_seconds=round(runtime_seconds, 6), evaluated_variants=evaluated_variants,
        status=status, parameters=parameters or {}, details=details or {},
        sale_revenue_eur=evaluation.sale_revenue_eur, sold=list(evaluation.sold),
    )
