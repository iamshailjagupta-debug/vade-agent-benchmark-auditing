from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
run = pd.read_csv(ROOT / "outputs" / "reconstructed_simulation_runs.csv")
summary = pd.read_csv(ROOT / "outputs" / "reconstructed_summary.csv")
paired = pd.read_csv(ROOT / "outputs" / "paired_policy_comparisons.csv")
seeds = pd.read_csv(ROOT / "data" / "seed_records.csv")
manifest = json.loads((ROOT / "data" / "seed_manifest.json").read_text())

expected = 144_000
assert len(run) == expected, (len(run), expected)
assert len(summary) == 144, len(summary)
assert len(paired) == 96, len(paired)
assert paired["bootstrap_reps"].eq(5000).all()
assert manifest["bootstrap_repetitions"] == 5000
assert manifest["bootstrap_seed"] == 20261219
assert len(seeds) == 8_000, len(seeds)
# Oracle lower-bound fields use -1 only when not applicable (open_unresolvable).
assert run.isna().sum().sum() == 0
assert run["oracle_applicable"].eq(~run["terminal_status"].eq("open_unresolvable")).all()
assert run.loc[~run["oracle_applicable"], ["oracle_min_checks", "oracle_gap_checks"]].eq(-1).all().all()
assert (run.loc[run["oracle_applicable"], ["oracle_min_checks", "oracle_gap_checks"]] >= 0).all().all()
oracle_consistency = run.groupby(["benchmark", "masking", "margin", "mask_id", "candidate"])["oracle_min_checks"].nunique(dropna=False)
assert oracle_consistency.eq(1).all()
key = ["benchmark", "masking", "margin", "mask_id", "policy", "candidate"]
assert not run.duplicated(key).any()
assert set(run["benchmark"]) == {"AgentDojo", "AppWorld", "tau3-bench retail", "MiniWoB++"}
assert set(run["policy"]) == {"uniform", "tightest_pair", "shared_leader"}
assert run.groupby("benchmark")["candidate"].nunique().eq(3).all()
assert run.groupby(["benchmark", "masking", "margin", "mask_id", "candidate"]).size().eq(3).all()
assert seeds.groupby(["benchmark", "masking"]).size().eq(1_000).all()
assert manifest["expected_policy_runs"] == expected
assert manifest["actual_policy_runs"] == expected

report = [
    "VADE corrected simulation output validation: PASS",
    f"Policy-run records: {len(run):,}",
    f"Summary groups: {len(summary):,}",
    f"Paired comparison groups: {len(paired):,}",
    f"Bootstrap repetitions per paired comparison: {int(paired['bootstrap_reps'].min()):,}",
    f"Resolvable oracle lower-bound rows: {int(run['oracle_applicable'].sum()):,}",
    f"Open-unresolvable rows (oracle not applicable): {int((~run['oracle_applicable']).sum()):,}",
    f"Maximum negative oracle gaps: {int((run.loc[run['oracle_applicable'], 'oracle_gap_checks'] < 0).sum()):,}",
    f"Mask/priority seed records: {len(seeds):,}",
    f"Missing cells in run records: {int(run.isna().sum().sum())}",
    f"Duplicate run keys: {int(run.duplicated(key).sum())}",
    "Benchmarks: " + ", ".join(sorted(run.benchmark.unique())),
    "Policies: " + ", ".join(sorted(run.policy.unique())),
    "All four benchmarks contain three candidate choices: PASS",
    "Every candidate/mask/margin condition has exactly three policy runs: PASS",
    "Seed manifest run count matches records: PASS",
]
(ROOT / "outputs" / "validation_report.txt").write_text("\n".join(report) + "\n")
print("\n".join(report))
