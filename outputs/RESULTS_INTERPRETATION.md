# Corrected simulation: descriptive results and interpretation boundary

## Execution audit

The completed run contains 144,000 policy-run records, 144 summary groups, 96 paired-comparison groups and 8,000 mask/priority seed records. The run-record CSV has no missing cells or duplicate run keys. Each benchmark has three candidate choices; each candidate/mask/margin condition has all three policies.

## Paired uncertainty and interaction outputs

The final condition-level paired-comparison file uses 5,000 percentile-bootstrap repetitions (seed 20261219) for each of the 96 benchmark × masking × margin × candidate × comparator comparisons. The `analysis/` directory contains equal-weight stratified effects across the four masking-by-margin conditions and exploratory policy-by-masking, policy-by-margin, and policy-by-candidate contrasts. These are conditional Monte Carlo intervals, not task-population confidence intervals, and are not adjusted for multiple comparisons.

## Pooled descriptive means

Across all equally weighted benchmark, masking, margin and candidate conditions, the mean number of checks was:

| Policy | Mean checks |
|---|---:|
| Uniform | 37.640 |
| Tightest pair | 31.507 |
| Shared-leader heuristic | 31.956 |

The shared-leader heuristic used 5.684 fewer checks on average than uniform, but 0.449 more checks than tightest pair. Thus, these results do **not** support a general claim that shared leader outperforms tightest pair.

## Heterogeneity by benchmark

Mean checks averaged over candidates, margins and masking mechanisms:

| Benchmark | Uniform | Tightest pair | Shared leader |
|---|---:|---:|---:|
| AgentDojo | 58.19 | 52.23 | 52.77 |
| AppWorld | 34.91 | 24.70 | 27.95 |
| MiniWoB++ | 46.11 | 41.36 | 37.68 |
| tau3-bench retail | 11.35 | 7.74 | 9.43 |

The shared-leader heuristic performs better than tightest pair on average in MiniWoB++, but worse on average in AgentDojo, AppWorld and tau3-bench retail. This heterogeneity is central to interpretation; a pooled average conceals benchmark-dependent behavior.

## Original unknowns and unresolved cases

AgentDojo contains 50 original unknown labels across its three models. These remain permanently unknown in the simulation. Because the synthetic procedure only masks additional observed P/F labels, some candidate claims remain open after all 60 synthetic masks are revealed. Those runs terminate as `open_unresolvable`. The other three panels have one or zero original unknown labels in total.

## Defensible conclusion

Under this aggregate-consistent synthetic reconstruction, shared-leader acquisition is more efficient than uniform acquisition on average, but it does not consistently outperform tightest-pair acquisition. Its relative performance varies by benchmark and condition. The experiment is exploratory and conditional on four fixed aggregate panels, an exchangeable pseudo-record construction, a 3:1 pass-weighted masking stress test, and the stated heuristic definitions.

These results do not establish population-level generalization, real-world acquisition effectiveness, or optimality of the manuscript's mathematical shared-leader certificate. Bootstrap intervals in `paired_policy_comparisons.csv` quantify Monte Carlo variation over mask replicates conditional on the fixed aggregate inputs; they are not benchmark-population confidence intervals.

## Ex-post outcome-informed lower-bound comparison

The run-level output contains an ex-post minimum-reveal benchmark for 120,000 resolvable policy-run rows; it is not applicable to the 24,000 open-unresolvable rows. Because the same realized pseudo-record completion is shared across policies, the lower bound is common to the three policies within a benchmark/masking/margin/candidate/replicate cell. It uses hidden synthetic outcomes and is therefore a hindsight benchmark, not an executable policy or an estimate of expected acquisition cost.

Equal-weighted mean excess checks above this lower bound (with replicate-level Monte Carlo 95% intervals) are:

| Benchmark | Uniform | Tightest pair | Shared leader |
|---|---:|---:|---:|
| AgentDojo | 33.123 [33.004, 33.243] | 15.244 [15.165, 15.323] | 16.869 [16.802, 16.935] |
| AppWorld | 21.889 [21.737, 22.040] | 11.680 [11.581, 11.778] | 14.923 [14.846, 15.000] |
| MiniWoB++ | 28.756 [28.672, 28.840] | 24.005 [23.873, 24.137] | 20.325 [20.203, 20.448] |
| tau3-bench retail | 6.855 [6.747, 6.962] | 3.243 [3.186, 3.300] | 4.934 [4.873, 4.994] |

The number of cells with an applicable bound is 4 of 12 for AgentDojo and 12 of 12 for each other panel. The bound-attainment rate is zero for all policies on AgentDojo; below 0.5% for all policies on AppWorld and MiniWoB++; and approximately 36%–40% on tau3-bench retail. These results describe excess inspections relative to a clairvoyant reference; they do not establish which policy is optimal when outcomes are unknown.
