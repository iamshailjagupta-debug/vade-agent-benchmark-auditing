"""VADE finite-batch bounds and corrected aggregate-consistent simulation.

This is a new reconstruction, not original author code. Aggregate P/F/U counts
are expanded into randomized pseudo-records; original U outcomes remain
permanently unknown. Only additionally masked P/F pseudo-records are revealable.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import csv
import json
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Counts:
    p: int
    f: int
    u: int

    @property
    def n(self) -> int:
        return self.p + self.f + self.u


def pair_bounds(a: Counts, b: Counts, delta: float = 0.0) -> Tuple[int, int, int]:
    if a.n != b.n:
        raise ValueError("Pairwise comparisons require equal denominators.")
    if not 0 <= delta < 1:
        raise ValueError("delta must be in [0, 1).")
    threshold = int(a.n * delta + 1e-12)
    lower = a.p - b.p - b.u
    upper = lower + a.u + b.u
    return lower, upper, threshold


def pair_status(a: Counts, b: Counts, delta: float = 0.0) -> str:
    lo, hi, threshold = pair_bounds(a, b, delta)
    if lo > threshold:
        return "supported"
    if hi <= threshold:
        return "excluded"
    return "open"


def pair_certificate_sizes(a: Counts, b: Counts, delta: float = 0.0):
    lo, _, threshold = pair_bounds(a, b, delta)
    q = threshold + 1 - lo
    m = a.u + b.u
    favorable = 0 if q <= 0 else (q if q <= m else None)
    unfavorable = max(0, m - q + 1)
    if unfavorable > m:
        unfavorable = None
    return favorable, unfavorable


def shared_leader_certificate(leader: Counts, rivals: Sequence[Counts], delta: float = 0.0):
    """Exact shared-leader certificate in O(J) time using its discrete convexity."""
    if not rivals:
        return 0
    if any(r.n != leader.n for r in rivals):
        raise ValueError("All models must have the same denominator.")
    b = int(leader.n * delta + 1e-12)
    q = [max(0, b + 1 - (leader.p - r.p - r.u)) for r in rivals]
    lower = max([0] + [qj - r.u for qj, r in zip(q, rivals)])
    upper = leader.u
    if lower > upper:
        return None
    q1 = -1
    q2 = 0
    for value in q:
        if value >= q1:
            q2, q1 = q1, value
        elif value > q2:
            q2 = value
    if q1 < 0:
        q1 = 0
    if q2 < 0:
        q2 = 0
    # f(x+1)-f(x) = 1 - #{j: q_j > x}; hence f decreases below q2,
    # is flat on [q2,q1], and increases above q1. Project this flat interval
    # onto the feasible integer interval [lower, upper].
    if upper < q2:
        x_star = upper
    elif lower > q1:
        x_star = lower
    else:
        x_star = max(lower, q2)
    return int(x_star + sum(max(0, qj - x_star) for qj in q))


def reopening_radius(leader: Counts, rivals: Sequence[Counts], delta: float = 0.0):
    b = int(leader.n * delta + 1e-12)
    gaps = [leader.p - r.p - r.u for r in rivals]
    if any(g <= b for g in gaps):
        return None
    return min(g - b for g in gaps)


def _read_aggregate_counts(data_csv: Path):
    grouped: Dict[str, Dict[str, Counts]] = {}
    with open(data_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            benchmark, model = row["benchmark"], row["model"]
            counts = Counts(int(row["evidence_pass_P"]), int(row["evidence_fail_F"]), int(row["unknown_U"]))
            if counts.n != 100:
                raise ValueError(f"Expected denominator 100 for {benchmark}/{model}; got {counts.n}.")
            grouped.setdefault(benchmark, {})[model] = counts
    if len(grouped) != 4 or any(len(models) != 3 for models in grouped.values()):
        raise ValueError("Expected exactly four benchmarks with three models each.")
    return grouped


def _make_masked_trial(model_counts, mask_n: int, mechanism: str, mask_rng: np.random.Generator):
    """Expand aggregate counts to pseudo-records and mask only observed P/F labels."""
    labels: Dict[str, List[Optional[int]]] = {}
    truth: Dict[str, List[Optional[int]]] = {}
    revealable: Dict[str, set] = {}
    for model, c in model_counts.items():
        vals: List[Optional[int]] = ([1] * c.p) + ([0] * c.f) + ([None] * c.u)
        vals = list(mask_rng.permutation(vals))
        known = [i for i, value in enumerate(vals) if value is not None]
        if mask_n > len(known):
            raise ValueError(f"Cannot mask {mask_n} observed records for {model}; only {len(known)} available.")
        if mechanism == "uniform":
            hidden = list(mask_rng.choice(known, size=mask_n, replace=False))
        elif mechanism == "pass_weighted":
            # Explicit synthetic stress-test: a pass is 3x as likely as a fail to be masked.
            weights = np.array([3.0 if vals[i] == 1 else 1.0 for i in known], dtype=float)
            keys = mask_rng.exponential(1.0, size=len(known)) / weights
            hidden = [known[i] for i in np.argsort(keys)[:mask_n]]
        else:
            raise ValueError(f"Unknown masking mechanism: {mechanism}")
        original = list(vals)
        for i in hidden:
            vals[i] = None
        labels[model] = vals
        truth[model] = original
        revealable[model] = set(int(i) for i in hidden)
    return labels, truth, revealable


def _joint_pair_states_from_counts(p_counts, u_counts, candidate: str, delta: float, n: int):
    states = []
    threshold = int(n * delta + 1e-12)
    for rival in sorted(m for m in p_counts if m != candidate):
        lo = p_counts[candidate] - p_counts[rival] - u_counts[rival]
        hi = lo + u_counts[candidate] + u_counts[rival]
        status = "supported" if lo > threshold else ("excluded" if hi <= threshold else "open")
        states.append({"rival": rival, "lower": lo, "upper": hi, "status": status})
    return states

def _joint_status(pair_states) -> str:
    if all(x["status"] == "supported" for x in pair_states):
        return "supported"
    if any(x["status"] == "excluded" for x in pair_states):
        return "excluded"
    return "open"


def _priority_choice(pool, priorities):
    if not pool:
        return None
    return min(pool, key=lambda item: (priorities[item[0]][item[1]], item[0], item[1]))


def simulate_one(masked_labels, truth_labels, revealable, priorities, candidate: str,
                 policy: str, delta: float):
    """Deterministic adaptive acquisition under shared pre-generated priorities."""
    hidden = {m: set(v) for m, v in revealable.items()}
    n = len(masked_labels[candidate])
    p_counts = {m: sum(v == 1 for v in vals) for m, vals in masked_labels.items()}
    u_counts = {m: sum(v is None for v in vals) for m, vals in masked_labels.items()}
    checks = 0
    while True:
        pair_states = _joint_pair_states_from_counts(p_counts, u_counts, candidate, delta, n)
        status = _joint_status(pair_states)
        if status != "open":
            return checks, status

        if not any(hidden.values()):
            return checks, "open_unresolvable"

        all_pool = [(m, i) for m in sorted(hidden) for i in hidden[m]]
        if policy == "uniform":
            chosen = _priority_choice(all_pool, priorities)
        elif policy in ("tightest_pair", "shared_leader"):
            open_pairs = [p for p in pair_states if p["status"] == "open"]
            candidate_pool = [(candidate, i) for i in hidden[candidate]]
            if policy == "shared_leader" and len(open_pairs) >= 2 and candidate_pool:
                chosen = _priority_choice(candidate_pool, priorities)
            else:
                actionable = []
                for pair in open_pairs:
                    rival = pair["rival"]
                    pool = ([(candidate, i) for i in hidden[candidate]] +
                            [(rival, i) for i in hidden[rival]])
                    if pool:
                        actionable.append((pair["lower"], rival, pool))
                if not actionable:
                    return checks, "open_unresolvable"
                _, _, pool = min(actionable, key=lambda x: (x[0], x[1]))
                chosen = _priority_choice(pool, priorities)
        else:
            raise ValueError(f"Unknown policy: {policy}")

        if chosen is None:
            return checks, "open_unresolvable"
        model, index = chosen
        value = truth_labels[model][index]
        hidden[model].remove(index)
        u_counts[model] -= 1
        if value == 1:
            p_counts[model] += 1
        checks += 1


def oracle_minimum_checks(masked_labels, truth_labels, revealable, candidate: str, delta: float):
    """Return an ex-post outcome-informed minimum reveal count.

    The oracle knows the hidden values of synthetically masked P/F records,
    but it cannot reveal permanently unknown source U records. It finds the
    smallest subset of revealable records that would reach the same terminal
    classification as exhaustive revelation. This is a hindsight lower bound,
    not an implementable acquisition policy. For open_unresolvable outcomes
    no finite decision certificate exists in the restricted revealable pool;
    return (None, status).
    """
    n = len(masked_labels[candidate])
    b = int(n * delta + 1e-12)
    p0 = {m: sum(v == 1 for v in vals) for m, vals in masked_labels.items()}
    u0 = {m: sum(v is None for v in vals) for m, vals in masked_labels.items()}
    rivals = sorted(m for m in p0 if m != candidate)

    initial_states = _joint_pair_states_from_counts(p0, u0, candidate, delta, n)
    initial_status = _joint_status(initial_states)
    if initial_status != "open":
        return 0, initial_status

    # Determine the terminal status if every synthetic mask were revealed.
    p_full = dict(p0)
    u_full = dict(u0)
    for model, indices in revealable.items():
        for index in indices:
            u_full[model] -= 1
            if truth_labels[model][index] == 1:
                p_full[model] += 1
    full_status = _joint_status(
        _joint_pair_states_from_counts(p_full, u_full, candidate, delta, n)
    )
    if full_status == "open":
        return None, "open_unresolvable"

    if full_status == "supported":
        q = [max(0, b + 1 - (p0[candidate] - p0[r] - u0[r])) for r in rivals]
        candidate_passes = sum(truth_labels[candidate][i] == 1 for i in revealable[candidate])
        rival_failures = [
            sum(truth_labels[r][i] == 0 for i in revealable[r]) for r in rivals
        ]
        lower = max([0] + [qj - fj for qj, fj in zip(q, rival_failures)])
        upper = candidate_passes
        if lower > upper:
            raise AssertionError("Full-data supported status but oracle favorable certificate is infeasible.")
        best = min(
            x + sum(max(0, qj - x) for qj in q)
            for x in range(lower, upper + 1)
        )
        return int(best), "supported"

    # Joint exclusion requires excluding at least one candidate-rival claim.
    candidate_failures = sum(truth_labels[candidate][i] == 0 for i in revealable[candidate])
    costs = []
    for rival in rivals:
        lower = p0[candidate] - p0[rival] - u0[rival]
        upper = lower + u0[candidate] + u0[rival]
        needed = max(0, upper - b)
        rival_passes = sum(truth_labels[rival][i] == 1 for i in revealable[rival])
        if needed <= candidate_failures + rival_passes:
            costs.append(needed)
    if not costs:
        raise AssertionError("Full-data excluded status but oracle unfavorable certificate is infeasible.")
    return int(min(costs)), "excluded"

def _seed_int(seed_sequence: np.random.SeedSequence) -> int:
    return int(seed_sequence.generate_state(1, dtype=np.uint64)[0])


def _run_block(args):
    benchmark, mechanism, model_counts, seed_pairs, mask_n = args
    candidates = sorted(model_counts)
    margins = (0.0, 0.05)
    policies = ("uniform", "tightest_pair", "shared_leader")
    rows = []
    seed_rows = []
    permanent_unknown_total = sum(c.u for c in model_counts.values())
    for mask_id, mask_seed, priority_seed in seed_pairs:
        mask_rng = np.random.default_rng(mask_seed)
        priority_rng = np.random.default_rng(priority_seed)
        masked, truth, revealable = _make_masked_trial(model_counts, mask_n, mechanism, mask_rng)
        priorities = {m: priority_rng.random(len(vals)) for m, vals in masked.items()}
        seed_rows.append({"benchmark": benchmark, "masking": mechanism, "mask_id": mask_id,
                          "mask_seed": mask_seed, "priority_seed": priority_seed})
        for candidate in candidates:
            for margin in margins:
                oracle_checks, oracle_status = oracle_minimum_checks(
                    masked, truth, revealable, candidate, margin
                )
                for policy in policies:
                    checks, terminal = simulate_one(masked, truth, revealable, priorities,
                                                     candidate, policy, margin)
                    if terminal != oracle_status:
                        raise AssertionError(
                            f"Policy terminal status {terminal} != oracle status {oracle_status}."
                        )
                    rows.append({
                        "benchmark": benchmark, "masking": mechanism, "margin": margin,
                        "mask_id": mask_id, "policy": policy, "candidate": candidate,
                        "checks": checks, "terminal_status": terminal,
                        "oracle_applicable": oracle_checks is not None,
                        "oracle_min_checks": int(oracle_checks) if oracle_checks is not None else -1,
                        "oracle_gap_checks": int(checks - oracle_checks) if oracle_checks is not None else -1,
                        "original_unknown_total": permanent_unknown_total,
                        "synthetic_masked_total": mask_n * len(model_counts),
                        "candidate_original_unknown": model_counts[candidate].u,
                        "candidate_synthetic_masked": mask_n,
                        "mask_seed": mask_seed, "priority_seed": priority_seed,
                    })
    return rows, seed_rows


def run_reconstructed_simulation(data_csv, output_csv, summary_csv, paired_csv,
                                 manifest_json, seed=20261215, masks=1000,
                                 mask_n=20, bootstrap_reps=250):
    """Run 4 benchmarks x 3 candidate leaders x 2 masks x 2 margins x 3 policies."""
    import pandas as pd

    data_csv = Path(data_csv)
    output_csv, summary_csv, paired_csv, manifest_json = map(Path, (output_csv, summary_csv, paired_csv, manifest_json))
    grouped = _read_aggregate_counts(data_csv)
    mechanisms = ("uniform", "pass_weighted")
    margins = (0.0, 0.05)
    policies = ("uniform", "tightest_pair", "shared_leader")
    from concurrent.futures import ProcessPoolExecutor
    import os

    root = np.random.SeedSequence(seed)
    mask_children = root.spawn(len(grouped) * len(mechanisms) * masks)
    blocks = []
    child_idx = 0
    for benchmark in sorted(grouped):
        for mechanism in mechanisms:
            seed_pairs = []
            for mask_id in range(masks):
                mask_ss = mask_children[child_idx]
                child_idx += 1
                mask_ss_child, priority_ss_child = mask_ss.spawn(2)
                seed_pairs.append((mask_id, _seed_int(mask_ss_child), _seed_int(priority_ss_child)))
            blocks.append((benchmark, mechanism, grouped[benchmark], seed_pairs, mask_n))

    workers = min(len(blocks), max(1, (os.cpu_count() or 2) - 1))
    with ProcessPoolExecutor(max_workers=workers) as executor:
        block_results = list(executor.map(_run_block, blocks))
    records = [row for block_rows, _ in block_results for row in block_rows]
    seed_records = [row for _, block_seeds in block_results for row in block_seeds]

    df = pd.DataFrame.from_records(records)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)

    group_cols = ["benchmark", "masking", "margin", "candidate", "policy"]
    df["_oracle_min_checks_valid"] = df["oracle_min_checks"].where(df["oracle_applicable"])
    df["_oracle_gap_checks_valid"] = df["oracle_gap_checks"].where(df["oracle_applicable"])
    summary = (df.groupby(group_cols, dropna=False)
        .agg(n=("checks", "size"), mean_checks=("checks", "mean"),
             sd_checks=("checks", "std"), median_checks=("checks", "median"),
             mean_oracle_min_checks=("_oracle_min_checks_valid", "mean"),
             mean_excess_checks_vs_oracle=("_oracle_gap_checks_valid", "mean"),
             supported_rate=("terminal_status", lambda x: (x == "supported").mean()),
             excluded_rate=("terminal_status", lambda x: (x == "excluded").mean()),
             open_unresolvable_rate=("terminal_status", lambda x: (x == "open_unresolvable").mean()))
        .reset_index())
    summary.to_csv(summary_csv, index=False)

    paired_rows = []
    pair_groups = df.groupby(["benchmark", "masking", "margin", "candidate"], sort=True)
    boot_seed = 20261219
    boot_counter = 0
    for keys, group in pair_groups:
        wide = group.pivot(index="mask_id", columns="policy", values="checks").sort_index()
        for comparator in ("uniform", "tightest_pair"):
            diff = (wide["shared_leader"] - wide[comparator]).to_numpy(dtype=float)
            rng = np.random.default_rng(boot_seed + boot_counter)
            boot_counter += 1
            draws = rng.integers(0, len(diff), size=(bootstrap_reps, len(diff)))
            boot_means = diff[draws].mean(axis=1)
            paired_rows.append({
                "benchmark": keys[0], "masking": keys[1], "margin": keys[2],
                "candidate": keys[3], "comparison": f"shared_leader_minus_{comparator}",
                "n_paired_masks": len(diff), "mean_check_difference": float(diff.mean()),
                "median_check_difference": float(np.median(diff)),
                "shared_leader_fewer_checks_rate": float((diff < 0).mean()),
                "tie_rate": float((diff == 0).mean()),
                "bootstrap_95ci_low": float(np.quantile(boot_means, 0.025)),
                "bootstrap_95ci_high": float(np.quantile(boot_means, 0.975)),
                "bootstrap_reps": bootstrap_reps,
            })
    paired = pd.DataFrame(paired_rows)
    paired.to_csv(paired_csv, index=False)

    seed_manifest = {
        "experiment_name": "VADE corrected aggregate-consistent acquisition simulation",
        "status": "new reconstruction; not original author code or original manuscript simulation",
        "master_seed": seed,
        "seed_generator": "NumPy SeedSequence + default_rng (PCG64)",
        "numpy_version": np.__version__,
        "python_version": __import__("platform").python_version(),
        "benchmark_names": sorted(grouped),
        "models_per_benchmark": 3,
        "candidate_leaders": "all three models evaluated in turn",
        "masking_mechanisms": list(mechanisms),
        "synthetic_masked_observed_records_per_model": mask_n,
        "original_unknown_handling": "permanently unknown; never assigned truth and never revealable",
        "pseudo_record_construction": "aggregate P/F labels randomly permuted across 100 slots; original U slots remain None; not task-level source records",
        "margins": list(margins),
        "policies": list(policies),
        "policy_definitions": {
            "uniform": "lowest pre-generated priority among all currently revealable synthetic masks",
            "tightest_pair": "open rival with smallest lower gap (ties by rival name), then lowest priority among revealable candidate/rival records",
            "shared_leader": "while at least two pairwise claims are open and candidate records remain revealable, select lowest-priority candidate record; otherwise use tightest actionable pair",
        },
        "common_random_numbers": "same masked records and same per-record priorities reused across all policies, candidate choices, and margins within each benchmark/masking/mask replicate",
        "mask_seed_records": len(seed_records),
        "expected_policy_runs": len(grouped) * 3 * len(mechanisms) * masks * len(margins) * len(policies),
        "actual_policy_runs": int(len(df)),
        "bootstrap_repetitions": bootstrap_reps,
        "bootstrap_seed": 20261219,
        "oracle_lower_bound": "ex-post, outcome-informed minimum reveal count to reach the same terminal supported/excluded classification; NaN for open_unresolvable; not an implementable policy",
        "bootstrap_intervals": "paired Monte Carlo intervals across mask replicates conditional on aggregate inputs; not population-generalization intervals",
        "output_files": [str(output_csv.name), str(summary_csv.name), str(paired_csv.name)],
        "seed_records_file": "seed_records.csv",
    }
    manifest_json.write_text(json.dumps(seed_manifest, indent=2) + "\n", encoding="utf-8")
    pd.DataFrame(seed_records).to_csv(manifest_json.parent / "seed_records.csv", index=False)
    return int(len(df))
