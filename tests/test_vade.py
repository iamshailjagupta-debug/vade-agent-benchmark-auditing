import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from vade import (Counts, pair_bounds, pair_status, pair_certificate_sizes,
                  shared_leader_certificate, reopening_radius, _make_masked_trial,
                  simulate_one)


def test_pair_bounds_and_certificates():
    a, b = Counts(70, 20, 10), Counts(60, 30, 10)
    assert pair_bounds(a, b, 0) == (0, 20, 0)
    assert pair_status(a, b, 0) == "open"
    assert pair_certificate_sizes(a, b, 0) == (1, 20)


def test_shared_leader_certificate():
    leader = Counts(70, 20, 10)
    r1, r2 = Counts(66, 24, 10), Counts(65, 25, 10)
    assert shared_leader_certificate(leader, [r1, r2], 0) == 7


def test_reopening_radius():
    leader = Counts(80, 20, 0)
    r1, r2 = Counts(70, 30, 0), Counts(75, 25, 0)
    assert reopening_radius(leader, [r1, r2], 0) == 5


def test_unequal_denominators_rejected():
    try:
        pair_bounds(Counts(5, 5, 0), Counts(4, 4, 1), 0)
    except ValueError:
        return
    assert False


def test_original_unknowns_are_permanent_and_not_revealable():
    counts = {"A": Counts(5, 3, 2), "B": Counts(4, 4, 2), "C": Counts(3, 5, 2)}
    labels, truth, revealable = _make_masked_trial(counts, 2, "uniform", np.random.default_rng(7))
    for model in counts:
        assert sum(x is None for x in labels[model]) == counts[model].u + 2
        assert len(revealable[model]) == 2
        assert all(truth[model][i] in (0, 1) for i in revealable[model])
        assert sum(truth[model][i] is None for i in range(10)) == counts[model].u


def test_policy_runs_are_deterministic_given_shared_priorities():
    counts = {"A": Counts(7, 3, 0), "B": Counts(5, 5, 0), "C": Counts(4, 6, 0)}
    labels, truth, revealable = _make_masked_trial(counts, 2, "uniform", np.random.default_rng(11))
    priorities = {m: np.random.default_rng(i).random(10) for i, m in enumerate(counts)}
    a = simulate_one(labels, truth, revealable, priorities, "A", "shared_leader", 0.0)
    b = simulate_one(labels, truth, revealable, priorities, "A", "shared_leader", 0.0)
    assert a == b


def test_oracle_lower_bound_supported_uses_shared_candidate_pass():
    from vade import oracle_minimum_checks
    masked = {"A": [1, None], "B": [0, None], "C": [0, None]}
    truth = {"A": [1, 1], "B": [0, 0], "C": [0, 0]}
    revealable = {"A": {1}, "B": {1}, "C": {1}}
    assert oracle_minimum_checks(masked, truth, revealable, "A", 0.0) == (1, "supported")


def test_oracle_lower_bound_excluded_uses_candidate_failures():
    from vade import oracle_minimum_checks
    masked = {"A": [None, None], "B": [0, 0], "C": [0, 0]}
    truth = {"A": [0, 0], "B": [0, 0], "C": [0, 0]}
    revealable = {"A": {0, 1}, "B": set(), "C": set()}
    assert oracle_minimum_checks(masked, truth, revealable, "A", 0.0) == (2, "excluded")


def test_oracle_lower_bound_marks_permanently_open_case_not_applicable():
    from vade import oracle_minimum_checks
    masked = {"A": [None, None], "B": [None, 0], "C": [None, 0]}
    truth = {"A": [None, 0], "B": [None, 0], "C": [None, 0]}
    revealable = {"A": {1}, "B": set(), "C": set()}
    assert oracle_minimum_checks(masked, truth, revealable, "A", 0.0) == (None, "open_unresolvable")


def test_shared_leader_closed_form_matches_bruteforce_small_instances():
    from itertools import product
    choices = [Counts(p, 3 - p - u, u) for p in range(4) for u in range(4 - p)]
    for leader in choices:
        for r1, r2 in product(choices, repeat=2):
            b = 0
            qs = [max(0, b + 1 - (leader.p - r.p - r.u)) for r in (r1, r2)]
            brute = [
                x + sum(max(0, qj - x) for qj in qs)
                for x in range(leader.u + 1)
                if max(0, qs[0] - x) <= r1.u and max(0, qs[1] - x) <= r2.u
            ]
            expected = min(brute) if brute else None
            assert shared_leader_certificate(leader, [r1, r2], 0.0) == expected
