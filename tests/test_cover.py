"""solve_cover: the best repo per piece when every distinct repo costs something."""

import itertools
import random
import time

import pytest

from puzzle.config import load_config
from puzzle.cover import TooManyChoices, solve_cover


def total(value, cost, pick):
    return sum(value[p][r] for p, r in pick.items()) - sum(cost[r] for r in set(pick.values()))


def brute(value, cost):
    pieces = [p for p in value if value[p]]
    return max(total(value, cost, dict(zip(pieces, choice, strict=True)))
               for choice in itertools.product(*(value[p] for p in pieces)))


def random_case(rng, n_pieces, n_repos, density, steps):
    repos = [f"r{i}" for i in range(n_repos)]
    value = {f"p{i}": {r: rng.choice(steps) for r in repos if rng.random() < density} for i in range(n_pieces)}
    for options in value.values():
        options.setdefault(rng.choice(repos), rng.choice(steps))
    return value, {r: rng.choice((0, 0.15, 0.5, 2.0)) for r in repos}


def test_matches_brute_force():
    rng = random.Random(7)
    for i in range(1500):
        steps = (0.0, 1 / 3, 2 / 3, 1.0) if i % 2 else [rng.random() for _ in range(6)]
        value, cost = random_case(rng, rng.randint(1, 5), rng.randint(1, 5), rng.random(), steps)
        pick = solve_cover(value, cost)
        assert set(pick) == set(value) and all(r in value[p] for p, r in pick.items())
        assert total(value, cost, pick) == pytest.approx(brute(value, cost)), (value, cost, pick)


def test_one_repo_replaces_another_when_it_does_the_whole_job():
    value = {"tables": {"rich": 1.0}, "progress": {"tqdm": 1.0, "rich": 1.0}}
    assert solve_cover(value, {"rich": 0.15, "tqdm": 0.15}) == {"tables": "rich", "progress": "rich"}


def test_a_worse_fit_is_not_worth_one_dependency_less():
    value = {"tables": {"rich": 1.0}, "progress": {"tqdm": 1.0, "rich": 2.33 / 3}}
    assert solve_cover(value, {"rich": 0.15, "tqdm": 0.15}) == {"tables": "rich", "progress": "tqdm"}


def test_an_exact_tie_keeps_the_better_fit():
    value = {"a": {"x": 1.0}, "b": {"y": 1.0, "x": 0.75}}
    assert solve_cover(value, {"x": 0.25, "y": 0.25}) == {"a": "x", "b": "y"}


def test_ties_go_to_the_first_repo_in_the_given_order():
    value = {"a": {"x": 1.0, "y": 1.0}, "b": {"y": 1.0, "x": 1.0}}
    assert set(solve_cover(value, {"x": 0.1, "y": 0.1}).values()) == {"x"}
    assert set(solve_cover(value, {"y": 0.1, "x": 0.1}).values()) == {"y"}
    assert solve_cover({"a": {"x": 1.0, "y": 1.0}}, {"y": 0.1, "x": 0.1}) == {"a": "y"}


def test_the_order_of_pieces_does_not_matter():
    rng = random.Random(3)
    for _ in range(200):
        value, cost = random_case(rng, 5, 5, 0.6, (0.0, 1 / 3, 2 / 3, 1.0))
        shuffled = dict(sorted(value.items(), key=lambda _: rng.random()))
        assert solve_cover(value, cost) == solve_cover(shuffled, cost)


def test_edge_cases():
    assert solve_cover({}, {}) == {}
    assert solve_cover({"a": {}, "b": {"x": 0.2}}, {"x": 5.0}) == {"b": "x"}, "no option: left out; costly: still covered"
    assert solve_cover({"a": {"x": -1.0, "y": -2.0}}, {"x": 0, "y": 0}) == {"a": "x"}
    with pytest.raises(KeyError):
        solve_cover({"a": {"x": 1.0}}, {})
    with pytest.raises(ValueError):
        solve_cover({"a": {"x": 1.0}}, {"x": -1.0})
    with pytest.raises(ValueError):
        solve_cover({"a": {"x": float("nan")}}, {"x": 1.0})


@pytest.mark.parametrize("pieces,repos", [(30, 10), (10, 30)])
def test_fast_enough_for_a_big_plan(pieces, repos):
    rng = random.Random(1)
    for density in (0.1, 0.3, 0.9):
        value, _ = random_case(rng, pieces, repos, density, (0.0, 1 / 3, 2 / 3, 7 / 9, 8 / 9, 1.0))
        t0 = time.perf_counter()
        solve_cover(value, {f"r{i}": 0.15 for i in range(repos)})
        assert time.perf_counter() - t0 < 1.0, density


def test_it_gives_up_instead_of_taking_minutes():
    """40 dependencies that could all replace each other took 84 seconds. The limit counts steps, not seconds, so
    the same plan ends the same way on every computer."""
    limit = load_config()["merge"]["max_steps"]
    rng = random.Random(1)
    value, cost = random_case(rng, 40, 40, 0.5, (0.0, 1 / 3, 2 / 3, 7 / 9, 8 / 9, 1.0))
    t0 = time.perf_counter()
    with pytest.raises(TooManyChoices):
        solve_cover(value, {r: 0.15 for r in cost}, max_steps=limit)
    assert time.perf_counter() - t0 < 20


def test_the_limit_never_changes_an_answer():
    rng = random.Random(11)
    gave_up = 0
    for _ in range(300):
        value, cost = random_case(rng, 5, 5, 0.6, (0.0, 1 / 3, 2 / 3, 1.0))
        try:
            assert solve_cover(value, cost, max_steps=60) == solve_cover(value, cost)
        except TooManyChoices:
            gave_up += 1
    assert 0 < gave_up < 300


@pytest.mark.parametrize("pieces", [5, 10, 20])
def test_the_limit_leaves_room_for_real_plans(pieces):
    """Each piece has its own pick, and every pick does three other jobs too: more overlap than any plan so far."""
    limit = load_config()["merge"]["max_steps"]
    value = {f"p{i}": {f"r{i}": 1.0} | {f"r{(i + k) % pieces}": 1.0 for k in (1, 2, 3)} for i in range(pieces)}
    solve_cover(value, {f"r{i}": 0.15 for i in range(pieces)}, max_steps=limit)
