"""Algorytm genetyczny (rozdział 4.3.3).

Populacja składów „ewoluuje” przez pokolenia:
- selekcja turniejowa – z kilku losowych składów rodzicem zostaje najlepszy,
- krzyżowanie jednorodne – dziecko na każdej pozycji bierze zawodnika od jednego z rodziców,
- mutacja – z małym prawdopodobieństwem zawodnik na pozycji zmienia się na losowego dopuszczalnego,
- elitaryzm – najlepsze składy przechodzą do następnego pokolenia bez zmian.
Ocena składu: suma ocen minus kara za naruszenie ograniczeń. Stały seed = powtarzalny wynik.
"""
import random
import time

from app.algorithms.optimization.metaheuristic_tools import fitness, random_assignment
from app.algorithms.optimization.squad_problem import SquadProblem, SquadSolution, make_solution
from app.core.algorithm_parameters import DEFAULT_RANDOM_SEED, GENETIC_ALGORITHM


def solve_genetic_algorithm(problem: SquadProblem, seed: int = DEFAULT_RANDOM_SEED, **overrides) -> SquadSolution:
    parameters = {**GENETIC_ALGORITHM, **overrides}
    generator = random.Random(seed)
    start = time.perf_counter()
    evaluations = 0

    def score(individual):
        nonlocal evaluations
        evaluations += 1
        return fitness(problem, individual)

    population = [random_assignment(problem, generator) for _ in range(parameters["population_size"])]
    scores = [score(individual) for individual in population]
    best_feasible, best_feasible_value = None, float("-inf")
    history = []

    def remember_best():
        nonlocal best_feasible, best_feasible_value
        for individual, (value, feasible) in zip(population, scores):
            if feasible and value > best_feasible_value:
                best_feasible, best_feasible_value = list(individual), value

    def tournament():
        contestants = generator.sample(range(len(population)), parameters["tournament_size"])
        return population[max(contestants, key=lambda index: scores[index][0])]

    remember_best()
    for _ in range(parameters["generations"]):
        ranked = sorted(range(len(population)), key=lambda index: scores[index][0], reverse=True)
        next_population = [list(population[index]) for index in ranked[:parameters["elite_size"]]]
        while len(next_population) < parameters["population_size"]:
            mother, father = tournament(), tournament()
            if generator.random() < parameters["crossover_probability"]:
                child = [m if generator.random() < 0.5 else f for m, f in zip(mother, father)]
            else:
                child = list(mother)
            for slot_index in range(len(child)):
                if generator.random() < parameters["mutation_probability"]:
                    child[slot_index] = generator.choice(problem.eligible[slot_index])
            next_population.append(child)
        population = next_population
        scores = [score(individual) for individual in population]
        remember_best()
        history.append(round(best_feasible_value, 4) if best_feasible is not None else None)

    assignment = best_feasible if best_feasible is not None else population[0]
    return make_solution(problem, "genetic_algorithm", assignment, time.perf_counter() - start, evaluations,
                         parameters={**parameters, "seed": seed}, details={"best_objective_by_generation": history})
