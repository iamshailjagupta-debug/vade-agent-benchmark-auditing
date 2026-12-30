from pathlib import Path
import sys
from multiprocessing import freeze_support

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vade import run_reconstructed_simulation


def main():
    n = run_reconstructed_simulation(
        ROOT / "data" / "benchmark_aggregate_counts.csv",
        ROOT / "outputs" / "reconstructed_simulation_runs.csv",
        ROOT / "outputs" / "reconstructed_summary.csv",
        ROOT / "outputs" / "paired_policy_comparisons.csv",
        ROOT / "data" / "seed_manifest.json",
        seed=20261215,
        masks=1000,
        mask_n=20,
        bootstrap_reps=250,
    )
    print(f"Wrote {n:,} reconstructed policy runs.")


if __name__ == "__main__":
    freeze_support()
    main()
