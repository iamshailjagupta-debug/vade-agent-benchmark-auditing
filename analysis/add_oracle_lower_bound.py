"""Reconstruct deterministic synthetic masks from recorded seeds and attach
an ex-post outcome-informed minimum-reveal lower bound to existing policy runs.

This preserves all existing policy-run records and does not rerun/reorder policies.
"""
from pathlib import Path
import sys
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vade import _read_aggregate_counts, _make_masked_trial, oracle_minimum_checks

run_path = ROOT / "outputs" / "reconstructed_simulation_runs.csv"
seed_path = ROOT / "data" / "seed_records.csv"
counts_path = ROOT / "data" / "benchmark_aggregate_counts.csv"
run = pd.read_csv(run_path)
seeds = pd.read_csv(seed_path)
grouped = _read_aggregate_counts(counts_path)

oracle = {}
for s in seeds.itertuples(index=False):
    benchmark = s.benchmark
    masking = s.masking
    mask_id = int(s.mask_id)
    mask_rng = np.random.default_rng(int(s.mask_seed))
    masked, truth, revealable = _make_masked_trial(
        grouped[benchmark], 20, masking, mask_rng
    )
    for candidate in sorted(grouped[benchmark]):
        for margin in (0.0, 0.05):
            checks, status = oracle_minimum_checks(
                masked, truth, revealable, candidate, margin
            )
            oracle[(benchmark, masking, margin, mask_id, candidate)] = (checks, status)

keys = list(zip(run.benchmark, run.masking, run.margin, run.mask_id, run.candidate))
run["oracle_applicable"] = [oracle[k][0] is not None for k in keys]
run["oracle_min_checks"] = [int(oracle[k][0]) if oracle[k][0] is not None else -1 for k in keys]
run["oracle_gap_checks"] = [
    (int(checks) - int(oracle[k][0])) if oracle[k][0] is not None else -1
    for k, checks in zip(keys, run.checks)
]
# Ensure the reconstructed oracle status agrees with all three policy terminal statuses.
expected_status = [oracle[k][1] for k in keys]
if not np.array_equal(run.terminal_status.to_numpy(), np.asarray(expected_status)):
    bad = run.loc[run.terminal_status.to_numpy() != np.asarray(expected_status)].head()
    raise AssertionError(f"Oracle terminal-status mismatch:\n{bad}")
if (run.loc[run.oracle_applicable, "oracle_gap_checks"] < 0).any():
    raise AssertionError("A policy run used fewer checks than the oracle lower bound.")

run.to_csv(run_path, index=False)
summary = (run.groupby(["benchmark", "masking", "margin", "candidate", "policy"], dropna=False)
    .agg(n=("checks", "size"), mean_checks=("checks", "mean"),
         sd_checks=("checks", "std"), median_checks=("checks", "median"),
         mean_oracle_min_checks=("oracle_min_checks", lambda x: x[run.loc[x.index, "oracle_applicable"]].mean()),
         mean_excess_checks_vs_oracle=("oracle_gap_checks", lambda x: x[run.loc[x.index, "oracle_applicable"]].mean()),
         supported_rate=("terminal_status", lambda x: (x == "supported").mean()),
         excluded_rate=("terminal_status", lambda x: (x == "excluded").mean()),
         open_unresolvable_rate=("terminal_status", lambda x: (x == "open_unresolvable").mean()))
    .reset_index())
summary.to_csv(ROOT / "outputs" / "reconstructed_summary.csv", index=False)
print(f"Attached oracle lower bounds to {len(run):,} existing policy records.")
print(f"Resolvable supported/excluded records: {int(run.oracle_applicable.sum()):,}")
print(f"Open-unresolvable records (oracle not applicable): {int((~run.oracle_applicable).sum()):,}")
print(f"Maximum negative oracle gaps: {int((run.loc[run.oracle_applicable, 'oracle_gap_checks'] < 0).sum()):,}")
