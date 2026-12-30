"""Wspólne narzędzie metod konstrukcyjnych: obsadzanie pozycji według listy priorytetów.

Używają go: algorytm zachłanny (krok startowy), metody bazowe (ranking oceny, ocena/cena)
oraz losowy wybór. Różnią się tylko KOLEJNOŚCIĄ par (zawodnik, pozycja) na liście.

Żeby nie „przejeść” budżetu na pierwszych pozycjach i nie zostać z pustą pozycją, przed
każdym wstawieniem sprawdzamy rezerwę: czy po nim da się jeszcze obsadzić pozostałe pozycje
RÓŻNYMI zawodnikami (najmniej transferów, potem najtaniej; własny = 0 €) w budżecie i limicie.
Rezerwa to najtańsze przypisanie (algorytm węgierski na małej tabeli) – jeśli je zaakceptujemy,
skład na pewno da się dokończyć. (Poprawka 10.12.2026: wcześniej każdą pustą pozycję liczyliśmy
osobno, więc ten sam tani zawodnik mógł być „rezerwą” dla dwóch pozycji i zostawała pusta pozycja.)
Rozszerzenie (9.12.2026): gdy w zadaniu jest limit wieku, rezerwa najpierw minimalizuje liczbę
„starszych” zawodników; gdy jest sprzedaż, budżet = budżet + przychód z najlepszych sprzedaży
zawodników, którzy nie grają ani w składzie, ani w rezerwie (więc rezerwa na pewno się mieści).
Ostateczną poprawność składu i tak zawsze sprawdza evaluate_assignment.
"""
from app.algorithms.optimization.squad_problem import SquadProblem

# koszt jednego transferu w rezerwie: większy niż każdy możliwy koszt w euro,
# więc najpierw minimalizujemy liczbę transferów, potem wydatek
_SIGNING_WEIGHT = 10 ** 13
# „starszy” zawodnik w rezerwie (gdy jest limit wieku) – ważniejszy niż transfer i euro
_OLDER_WEIGHT = 10 ** 15


class Lineup:
    """Skład w budowie: kto gdzie gra, ile wydano, ile transferów."""

    def __init__(self, problem: SquadProblem):
        self.problem = problem
        self.assignment: list[int | None] = [None] * len(problem.slots)
        self.used: set[int] = set()
        self.spent = 0
        self.signings = 0
        self.older = 0
        self.checked = 0   # liczba rozważonych par (zawodnik, pozycja) – „sprawdzone warianty”

    def _options(self, slot_index: int, excluded: set[int]) -> list[tuple[int, int]]:
        """Najtańsze możliwości obsadzenia pozycji: lista (koszt rezerwy, zawodnik), max 11.

        Wystarczy 11 najtańszych: pustych pozycji jest najwyżej 11, więc w najtańszym
        przypisaniu każda pozycja dostaje kogoś z własnych 11 najtańszych.
        """
        options = []
        for player_index in self.problem.eligible[slot_index]:
            if player_index in excluded:
                continue
            candidate = self.problem.candidates[player_index]
            cost = 0 if candidate.is_own_player else _SIGNING_WEIGHT + candidate.cost_eur
            if self.problem.is_older[player_index]:
                cost += _OLDER_WEIGHT
            options.append((cost, player_index))
        options.sort()
        return options[:len(self.assignment)]

    def _reserve_fits(self, empty_slots: list[int], excluded: set[int], spent: int, signings_left: int,
                      older_left: int | None) -> bool:
        """Czy puste pozycje da się obsadzić różnymi zawodnikami w budżecie, limicie transferów i wieku."""
        reserve_players: list[int] = []
        total = 0
        if empty_slots:
            options = [self._options(slot_index, excluded) for slot_index in empty_slots]
            if any(not slot_options for slot_options in options):
                return False
            # szybka ścieżka: jeśli najtańsi zawodnicy pozycji są różni, to jest najtańsze przypisanie
            cheapest = [slot_options[0] for slot_options in options]
            if len({player for _, player in cheapest}) == len(cheapest):
                total = sum(cost for cost, _ in cheapest)
                reserve_players = [player for _, player in cheapest]
            else:
                result = _minimum_assignment(options)
                if result is None:
                    return False
                total, reserve_players = result
        older, rest = divmod(total, _OLDER_WEIGHT)
        signings, euros = divmod(rest, _SIGNING_WEIGHT)
        if signings > signings_left or (older_left is not None and older > older_left):
            return False
        budget = self.problem.budget_eur
        if self.problem.max_sales:
            budget += self.problem.sale_revenue(excluded | set(reserve_players))
        return spent + euros <= budget

    def can_place(self, slot_index: int, player_index: int) -> bool:
        """Czy można wstawić zawodnika, zostawiając rezerwę na resztę pustych pozycji."""
        self.checked += 1
        if self.assignment[slot_index] is not None or player_index in self.used:
            return False
        if self.problem.score[slot_index][player_index] <= 0:
            return False
        candidate = self.problem.candidates[player_index]
        cost = 0 if candidate.is_own_player else candidate.cost_eur
        signing = 0 if candidate.is_own_player else 1
        signings_left = self.problem.max_signings - self.signings - signing
        older_left = None
        if self.problem.max_older_players is not None:
            older_left = self.problem.max_older_players - self.older - self.problem.is_older[player_index]
            if older_left < 0:
                return False
        if signings_left < 0:
            return False
        empty_slots = [other for other in range(len(self.assignment))
                       if other != slot_index and self.assignment[other] is None]
        return self._reserve_fits(empty_slots, self.used | {player_index}, self.spent + cost, signings_left, older_left)

    def place(self, slot_index: int, player_index: int) -> None:
        candidate = self.problem.candidates[player_index]
        self.assignment[slot_index] = player_index
        self.used.add(player_index)
        self.older += self.problem.is_older[player_index]
        if not candidate.is_own_player:
            self.spent += candidate.cost_eur
            self.signings += 1

    def remove(self, slot_index: int) -> None:
        player_index = self.assignment[slot_index]
        if player_index is None:
            return
        candidate = self.problem.candidates[player_index]
        self.assignment[slot_index] = None
        self.used.discard(player_index)
        self.older -= self.problem.is_older[player_index]
        if not candidate.is_own_player:
            self.spent -= candidate.cost_eur
            self.signings -= 1

    def fill_in_order(self, pairs: list[tuple[int, int]]) -> None:
        """Przechodzi listę par (pozycja, zawodnik) i wstawia każdą, którą się da."""
        for slot_index, player_index in pairs:
            if None not in self.assignment:
                break
            if self.can_place(slot_index, player_index):
                self.place(slot_index, player_index)


def all_pairs(problem: SquadProblem) -> list[tuple[int, int]]:
    """Wszystkie dopuszczalne pary (pozycja, zawodnik)."""
    return [(slot_index, player_index) for slot_index, players in enumerate(problem.eligible) for player_index in players]


def _minimum_assignment(options: list[list[tuple[int, int]]]) -> tuple[int, list[int]] | None:
    """Najtańsze przypisanie pozycji do różnych zawodników (algorytm węgierski).

    options[i] – lista (koszt, zawodnik) dla i-tej pozycji. Zwraca (łączny koszt, wybrani zawodnicy)
    albo None, gdy nie da się obsadzić wszystkich pozycji różnymi zawodnikami.
    """
    players = sorted({player for slot_options in options for _, player in slot_options})
    column = {player: index for index, player in enumerate(players)}
    rows, columns = len(options), len(players)
    if columns < rows:
        return None
    impossible = _OLDER_WEIGHT * 100          # „zakazana” para (zawodnik nie gra na tej pozycji)
    cost = [[impossible] * columns for _ in range(rows)]
    for row, slot_options in enumerate(options):
        for value, player in slot_options:
            cost[row][column[player]] = value

    # algorytm węgierski (wersja z potencjałami) dla tabeli rows × columns, rows ≤ columns
    u, v = [0] * (rows + 1), [0] * (columns + 1)
    matched_row = [0] * (columns + 1)          # matched_row[j] – pozycja przypisana do kolumny j (1..rows)
    way = [0] * (columns + 1)
    for row in range(1, rows + 1):
        matched_row[0] = row
        current_column = 0
        minimum = [float("inf")] * (columns + 1)
        used = [False] * (columns + 1)
        while True:
            used[current_column] = True
            current_row = matched_row[current_column]
            delta, next_column = float("inf"), 0
            for j in range(1, columns + 1):
                if not used[j]:
                    reduced = cost[current_row - 1][j - 1] - u[current_row] - v[j]
                    if reduced < minimum[j]:
                        minimum[j], way[j] = reduced, current_column
                    if minimum[j] < delta:
                        delta, next_column = minimum[j], j
            for j in range(columns + 1):
                if used[j]:
                    u[matched_row[j]] += delta
                    v[j] -= delta
                else:
                    minimum[j] -= delta
            current_column = next_column
            if matched_row[current_column] == 0:
                break
        while current_column:
            previous = way[current_column]
            matched_row[current_column] = matched_row[previous]
            current_column = previous
    total = sum(cost[matched_row[j] - 1][j - 1] for j in range(1, columns + 1) if matched_row[j])
    chosen = [players[j - 1] for j in range(1, columns + 1) if matched_row[j]]
    return None if total >= impossible else (total, chosen)
