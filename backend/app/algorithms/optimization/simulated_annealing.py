"""Symulowane wyżarzanie (rozdział 4.3.4).

Jeden skład zmieniany krok po kroku. W każdym kroku sąsiedni skład:
- wymiana – na losowej pozycji losowy inny dopuszczalny zawodnik, albo
- zamiana – dwaj zawodnicy zamieniają się pozycjami (jeśli obaj mogą tam grać).
Lepszy sąsiad jest zawsze przyjmowany; gorszy – z prawdopodobieństwem exp(−pogorszenie / T).
Temperatura T maleje (T × współczynnik chłodzenia), więc na początku algorytm „zwiedza”,
a pod koniec już tylko poprawia. Stały seed = powtarzalny wynik.
"""
import math
import random
import time

from app.algorithms.optimization.metaheuristic_tools import fitness, random_assignment
from app.algorithms.optimization.squad_problem import SquadProblem, SquadSolution, make_solution
from app.core.algorithm_parameters import DEFAULT_RANDOM_SEED, SIMULATED_ANNEALING


def solve_simulated_annealing(problem: SquadProblem, seed: int = DEFAULT_RANDOM_SEED, **overrides) -> SquadSolution:
    parameters = {**SIMULATED_ANNEALING, **overrides}
    generator = random.Random(seed)
    start = time.perf_counter()

    current = random_assignment(problem, generator)
    current_value, current_feasible = fitness(problem, current)
    best_feasible = list(current) if current_feasible else None
    best_feasible_value = current_value if current_feasible else float("-inf")
    temperature = parameters["initial_temperature"]
    slots = len(current)
    history = []

    for step in range(parameters["iterations"]):
        neighbour = list(current)
        if generator.random() < parameters["swap_probability"]:
            first, second = generator.sample(range(slots), 2)
            neighbour[first], neighbour[second] = neighbour[second], neighbour[first]
        else:
            slot_index = generator.randrange(slots)
            neighbour[slot_index] = generator.choice(problem.eligible[slot_index])
        value, feasible = fitness(problem, neighbour)
        change = value - current_value
        if change >= 0 or generator.random() < math.exp(change / max(temperature, 1e-9)):
            current, current_value = neighbour, value
            if feasible and value > best_feasible_value:
                best_feasible, best_feasible_value = list(neighbour), value
        temperature *= parameters["cooling_rate"]
        if step % 1000 == 999:
            history.append(round(best_feasible_value, 4) if best_feasible is not None else None)

    assignment = best_feasible if best_feasible is not None else current
    return make_solution(problem, "simulated_annealing", assignment, time.perf_counter() - start,
                         parameters["iterations"] + 1, parameters={**parameters, "seed": seed},
                         details={"best_objective_every_1000_steps": history})
