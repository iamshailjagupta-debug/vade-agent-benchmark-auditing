# VADE: Auditing the Evidence Behind Agent Benchmark Rankings

**Validity-Aware Dynamic Evaluation (VADE)** is a finite-batch framework for assessing whether retained binary pass/fail/unknown evidence is sufficient to support a pre-specified agent-benchmark ranking claim.

This repository contains the IEEE-style research manuscript and a transparent, aggregate-consistent simulation reconstruction. It distinguishes mathematical evidence certificates from heuristic evidence-acquisition policies and from real-world audit effectiveness.

## Repository contents

- `manuscript/` — strengthened IEEE-style manuscript (PDF and editable DOCX) and revision summary.
- `src/` — VADE calculations, simulation launcher, and output validator.
- `tests/` — unit and finite-instance consistency tests.
- `data/` — aggregate P/F/U input counts, seed manifest, and per-replicate seeds.
- `outputs/` — reconstructed run-level records, policy summaries, paired comparisons, and validation report.
- `analysis/` — 5,000-repetition paired bootstrap, policy interaction analyses, and ex-post oracle lower-bound analyses.
- `docs/` — experimental design and revision documentation.

## Key methodological distinctions

1. **Finite-batch evidence claims.** VADE treats a benchmark ranking as a claim about retained evidence, not merely a reported score.
2. **Certificate size versus acquisition cost.** A minimum evidence certificate under a realized completion is not the expected cost of adaptively finding that evidence.
3. **Certificate versus heuristic.** The shared-leader certificate is a mathematical optimization. The simulated shared-leader policy is a heuristic and is not claimed to attain that optimum.
4. **Synthetic reconstruction versus benchmark replay.** The simulation expands aggregate pass/fail counts into randomized pseudo-records. It does not reconstruct original task-level records or actual evidence-retrieval sequences.
5. **Oracle lower bound.** The outcome-informed minimum-reveal calculation is a hindsight benchmark that uses hidden pseudo-record values. It is not an implementable policy and is not an expected audit cost.

## Reproducibility

Python 3.10 or later is required. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\\Scripts\\activate     # Windows PowerShell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
python src/run_simulation.py
python analysis/run_interaction_analysis.py
python analysis/oracle_lower_bound_analysis.py
python src/validate_outputs.py
```

The reconstruction uses master seed `20261215`, 1,000 mask replicates per benchmark/masking mechanism, 20 additional observed P/F records masked per model, two margins (0 and 0.05), and three policies. The main policy-run design contains:

`4 benchmarks × 3 candidate leaders × 2 masking mechanisms × 1,000 masks × 2 margins × 3 policies = 144,000 records`.

The interaction analysis regenerates paired condition-level intervals using 5,000 bootstrap repetitions (analysis seed documented in `analysis/analysis_metadata.json`). The oracle lower-bound analysis is run separately.

## Interpretation limits

- The four benchmark panels are fixed aggregate inputs, not a random sample of all agent benchmarks.
- Aggregate P/F/U counts do not identify task-level records, within-benchmark dependence, task difficulty, or evidence-missingness mechanisms.
- Uniform and pass-weighted masking are synthetic mechanisms; pass-weighted masking is a stress test, not an empirically calibrated missingness model.
- Original unknown (`U`) outcomes remain permanently unknown; only additional synthetic masks of originally observed P/F pseudo-records are revealable.
- The three acquisition policies are heuristics. Results do not establish global policy optimality or real-world audit-time savings.
- Bootstrap intervals quantify Monte Carlo variability conditional on the aggregate inputs and simulation design; they are not population-generalization intervals.
- The outcome-informed lower bound is undefined for open-unresolvable runs and applies only where a terminal supported/excluded classification is attainable in the simulated reveal pool.
- The aggregate input counts and their stated source provenance should be independently checked against a frozen public source release before formal publication.

## Data, permissions, and citation

See [`DATA_AND_LICENSE_NOTICE.md`](DATA_AND_LICENSE_NOTICE.md). This repository currently grants no explicit reuse license. Do not assume public visibility authorizes redistribution of third-party data or manuscript materials. `CITATION.cff` is provisional and should be updated when a versioned public release or DOI is available.
