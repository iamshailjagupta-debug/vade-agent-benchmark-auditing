# VADE policy interaction analysis

**Input:** `reconstructed_simulation_runs.csv` (144,000 run records).
**Bootstrap:** 5,000 percentile bootstrap repetitions; analysis seed `20261219`.
**Estimand:** paired difference in number of evidence checks, calculated as shared-leader checks minus comparator checks. Negative values favour shared leader.

## Design and dependence handling

- Policy comparisons are paired within benchmark, masking mechanism, margin, candidate and mask replicate.
- Margin contrasts preserve the same mask replicate across margins.
- Candidate contrasts preserve the common mask and priority replicate across candidate choices.
- Masking-mechanism contrasts are bootstrapped independently across mechanisms because the generated seeds differ between masking mechanisms.
- Overall estimates weight the four masking × margin conditions equally; resampling is stratified by masking mechanism and retains the two margins together within each mask replicate.
- Confidence intervals are conditional Monte Carlo intervals for this aggregate-consistent synthetic reconstruction; they do not represent task-population uncertainty.
- Intervals are exploratory and are not adjusted for the many comparisons.

## Data integrity checks

- Run records: 144,000; unique run keys: 144,000.
- Paired condition cells: 96 (expected 96).
- Each condition has 1000 mask replicates.
- Terminal-status disagreements across policies within paired runs: 0.
- Point estimates reproduce the previously shared candidate-level averages to rounding.

## Condition-level summary

| comparator    |   n_conditions |   shared_leader_lower_mean_checks_conditions |   shared_leader_higher_mean_checks_conditions |   ties_in_mean_conditions |   ci_entirely_below_zero |   ci_entirely_above_zero |   ci_crosses_or_touches_zero |
|:--------------|---------------:|---------------------------------------------:|----------------------------------------------:|--------------------------:|-------------------------:|-------------------------:|-----------------------------:|
| uniform       |             48 |                                           32 |                                             8 |                         8 |                       31 |                        8 |                            9 |
| tightest_pair |             48 |                                           16 |                                            24 |                         8 |                       15 |                       20 |                           13 |

## Overall stratified paired effects

Values below average the four masking × margin conditions with equal weight. Negative differences favour shared leader.
| benchmark         | candidate       | comparator    |   mean_check_difference_equal_weighted_4_conditions |   bootstrap_95ci_low |   bootstrap_95ci_high |   relative_check_saving_pct |
|:------------------|:----------------|:--------------|----------------------------------------------------:|---------------------:|----------------------:|----------------------------:|
| AgentDojo         | Claude 4.7      | uniform       |                                               0     |                0     |                 0     |                      -0     |
| AgentDojo         | Claude 4.7      | tightest_pair |                                               0     |                0     |                 0     |                      -0     |
| AgentDojo         | DeepSeek V4 Pro | uniform       |                                              -8.494 |               -8.55  |                -8.434 |                      14.666 |
| AgentDojo         | DeepSeek V4 Pro | tightest_pair |                                               0.662 |                0.63  |                 0.694 |                      -1.357 |
| AgentDojo         | OpenAI GPT-5.4  | uniform       |                                              -7.76  |               -7.828 |                -7.692 |                      13.7   |
| AgentDojo         | OpenAI GPT-5.4  | tightest_pair |                                               0.963 |                0.926 |                 1.002 |                      -2.01  |
| AppWorld          | Claude 4.7      | uniform       |                                             -18.019 |              -18.226 |               -17.819 |                      37.087 |
| AppWorld          | Claude 4.7      | tightest_pair |                                              -5.782 |               -6.026 |                -5.542 |                      15.906 |
| AppWorld          | DeepSeek V4 Pro | uniform       |                                              -3.32  |               -3.529 |                -3.109 |                      10.417 |
| AppWorld          | DeepSeek V4 Pro | tightest_pair |                                               7.148 |                7.021 |                 7.269 |                     -33.396 |
| AppWorld          | OpenAI GPT-5.4  | uniform       |                                               0.443 |                0.238 |                 0.648 |                      -1.824 |
| AppWorld          | OpenAI GPT-5.4  | tightest_pair |                                               8.363 |                8.238 |                 8.486 |                     -51.137 |
| MiniWoB++         | Claude 4.7      | uniform       |                                              -6.059 |               -6.219 |                -5.894 |                      11.669 |
| MiniWoB++         | Claude 4.7      | tightest_pair |                                              -3.141 |               -3.279 |                -2.998 |                       6.408 |
| MiniWoB++         | DeepSeek V4 Pro | uniform       |                                              -9.914 |              -10.124 |                -9.697 |                      22.144 |
| MiniWoB++         | DeepSeek V4 Pro | tightest_pair |                                              -3.358 |               -3.53  |                -3.191 |                       8.788 |
| MiniWoB++         | OpenAI GPT-5.4  | uniform       |                                              -9.319 |               -9.526 |                -9.095 |                      22.382 |
| MiniWoB++         | OpenAI GPT-5.4  | tightest_pair |                                              -4.539 |               -4.726 |                -4.351 |                      12.316 |
| tau3-bench retail | Claude 4.7      | uniform       |                                              -8.189 |               -8.321 |                -8.057 |                      34.567 |
| tau3-bench retail | Claude 4.7      | tightest_pair |                                              -0.786 |               -0.879 |                -0.693 |                       4.826 |
| tau3-bench retail | DeepSeek V4 Pro | uniform       |                                               0.05  |                0.003 |                 0.098 |                      -3.413 |
| tau3-bench retail | DeepSeek V4 Pro | tightest_pair |                                               0.533 |                0.49  |                 0.578 |                     -53.46  |
| tau3-bench retail | OpenAI GPT-5.4  | uniform       |                                               2.375 |                2.247 |                 2.506 |                     -26.734 |
| tau3-bench retail | OpenAI GPT-5.4  | tightest_pair |                                               5.326 |                5.233 |                 5.421 |                     -89.746 |

## Policy × masking interaction

Contrast is the pass-weighted minus uniform masking effect on the shared-leader-minus-comparator check difference, averaged over margins. Positive values mean shared leader becomes relatively more costly under pass-weighted masking.
| benchmark         | candidate       | comparison    |   interaction_estimate_checks |   bootstrap_95ci_low |   bootstrap_95ci_high |
|:------------------|:----------------|:--------------|------------------------------:|---------------------:|----------------------:|
| AgentDojo         | Claude 4.7      | uniform       |                         0     |                0     |                 0     |
| AgentDojo         | Claude 4.7      | tightest_pair |                         0     |                0     |                 0     |
| AgentDojo         | DeepSeek V4 Pro | uniform       |                         0.328 |                0.213 |                 0.443 |
| AgentDojo         | DeepSeek V4 Pro | tightest_pair |                         0.218 |                0.155 |                 0.282 |
| AgentDojo         | OpenAI GPT-5.4  | uniform       |                         0.423 |                0.287 |                 0.557 |
| AgentDojo         | OpenAI GPT-5.4  | tightest_pair |                         0.359 |                0.286 |                 0.433 |
| AppWorld          | Claude 4.7      | uniform       |                        -2.236 |               -2.639 |                -1.847 |
| AppWorld          | Claude 4.7      | tightest_pair |                         2.804 |                2.326 |                 3.291 |
| AppWorld          | DeepSeek V4 Pro | uniform       |                         2.091 |                1.671 |                 2.51  |
| AppWorld          | DeepSeek V4 Pro | tightest_pair |                         2.068 |                1.828 |                 2.321 |
| AppWorld          | OpenAI GPT-5.4  | uniform       |                         3.91  |                3.498 |                 4.317 |
| AppWorld          | OpenAI GPT-5.4  | tightest_pair |                         3.668 |                3.426 |                 3.919 |
| MiniWoB++         | Claude 4.7      | uniform       |                         1.029 |                0.696 |                 1.363 |
| MiniWoB++         | Claude 4.7      | tightest_pair |                         2.548 |                2.269 |                 2.833 |
| MiniWoB++         | DeepSeek V4 Pro | uniform       |                         5.308 |                4.877 |                 5.745 |
| MiniWoB++         | DeepSeek V4 Pro | tightest_pair |                         8.103 |                7.769 |                 8.443 |
| MiniWoB++         | OpenAI GPT-5.4  | uniform       |                         7.18  |                6.758 |                 7.608 |
| MiniWoB++         | OpenAI GPT-5.4  | tightest_pair |                         9.208 |                8.843 |                 9.576 |
| tau3-bench retail | Claude 4.7      | uniform       |                         1.341 |                1.08  |                 1.595 |
| tau3-bench retail | Claude 4.7      | tightest_pair |                         1.062 |                0.871 |                 1.255 |
| tau3-bench retail | DeepSeek V4 Pro | uniform       |                         0.273 |                0.179 |                 0.367 |
| tau3-bench retail | DeepSeek V4 Pro | tightest_pair |                        -0.285 |               -0.371 |                -0.2   |
| tau3-bench retail | OpenAI GPT-5.4  | uniform       |                         3.022 |                2.767 |                 3.271 |
| tau3-bench retail | OpenAI GPT-5.4  | tightest_pair |                         1.909 |                1.731 |                 2.097 |

## Policy × margin interaction

Contrast is the 5% margin effect minus the 0% margin effect on the shared-leader-minus-comparator difference, averaged across masking mechanisms. Positive values mean the 5% margin increases shared leader’s relative check cost.
| benchmark         | candidate       | comparison    |   interaction_estimate_checks |   bootstrap_95ci_low |   bootstrap_95ci_high |
|:------------------|:----------------|:--------------|------------------------------:|---------------------:|----------------------:|
| AgentDojo         | Claude 4.7      | uniform       |                         0     |                0     |                 0     |
| AgentDojo         | Claude 4.7      | tightest_pair |                         0     |                0     |                 0     |
| AgentDojo         | DeepSeek V4 Pro | uniform       |                       -16.988 |              -17.101 |               -16.874 |
| AgentDojo         | DeepSeek V4 Pro | tightest_pair |                         1.323 |                1.258 |                 1.39  |
| AgentDojo         | OpenAI GPT-5.4  | uniform       |                       -15.521 |              -15.657 |               -15.384 |
| AgentDojo         | OpenAI GPT-5.4  | tightest_pair |                         1.926 |                1.852 |                 2     |
| AppWorld          | Claude 4.7      | uniform       |                        -1.442 |               -1.736 |                -1.15  |
| AppWorld          | Claude 4.7      | tightest_pair |                         1.154 |                0.9   |                 1.413 |
| AppWorld          | DeepSeek V4 Pro | uniform       |                         7.926 |                7.732 |                 8.122 |
| AppWorld          | DeepSeek V4 Pro | tightest_pair |                         3.399 |                3.285 |                 3.514 |
| AppWorld          | OpenAI GPT-5.4  | uniform       |                         7.058 |                6.849 |                 7.262 |
| AppWorld          | OpenAI GPT-5.4  | tightest_pair |                         2.542 |                2.394 |                 2.691 |
| MiniWoB++         | Claude 4.7      | uniform       |                        -3.526 |               -3.87  |                -3.184 |
| MiniWoB++         | Claude 4.7      | tightest_pair |                        -3.322 |               -3.645 |                -2.989 |
| MiniWoB++         | DeepSeek V4 Pro | uniform       |                        -0.878 |               -1.214 |                -0.539 |
| MiniWoB++         | DeepSeek V4 Pro | tightest_pair |                        -1.918 |               -2.268 |                -1.568 |
| MiniWoB++         | OpenAI GPT-5.4  | uniform       |                        -0.906 |               -1.259 |                -0.556 |
| MiniWoB++         | OpenAI GPT-5.4  | tightest_pair |                        -1.596 |               -1.969 |                -1.224 |
| tau3-bench retail | Claude 4.7      | uniform       |                        -4.586 |               -4.72  |                -4.458 |
| tau3-bench retail | Claude 4.7      | tightest_pair |                        -0.885 |               -0.982 |                -0.789 |
| tau3-bench retail | DeepSeek V4 Pro | uniform       |                        -0.128 |               -0.218 |                -0.04  |
| tau3-bench retail | DeepSeek V4 Pro | tightest_pair |                        -1.042 |               -1.129 |                -0.958 |
| tau3-bench retail | OpenAI GPT-5.4  | uniform       |                        -3.712 |               -3.969 |                -3.459 |
| tau3-bench retail | OpenAI GPT-5.4  | tightest_pair |                        -7.504 |               -7.717 |                -7.29  |

## Policy × candidate interaction

Contrast is candidate 1 minus candidate 2 in the shared-leader-minus-comparator effect, averaged equally across masking mechanisms and margins. Positive values mean shared leader is relatively less efficient for candidate 1.
| benchmark         | comparison    | candidate_1     | candidate_2     |   interaction_estimate_checks |   bootstrap_95ci_low |   bootstrap_95ci_high |
|:------------------|:--------------|:----------------|:----------------|------------------------------:|---------------------:|----------------------:|
| AgentDojo         | uniform       | Claude 4.7      | DeepSeek V4 Pro |                         8.494 |                8.436 |                 8.55  |
| AgentDojo         | uniform       | Claude 4.7      | OpenAI GPT-5.4  |                         7.76  |                7.692 |                 7.827 |
| AgentDojo         | uniform       | DeepSeek V4 Pro | OpenAI GPT-5.4  |                        -0.734 |               -0.798 |                -0.67  |
| AgentDojo         | tightest_pair | Claude 4.7      | DeepSeek V4 Pro |                        -0.662 |               -0.694 |                -0.63  |
| AgentDojo         | tightest_pair | Claude 4.7      | OpenAI GPT-5.4  |                        -0.963 |               -0.998 |                -0.926 |
| AgentDojo         | tightest_pair | DeepSeek V4 Pro | OpenAI GPT-5.4  |                        -0.302 |               -0.346 |                -0.256 |
| AppWorld          | uniform       | Claude 4.7      | DeepSeek V4 Pro |                       -14.698 |              -14.976 |               -14.417 |
| AppWorld          | uniform       | Claude 4.7      | OpenAI GPT-5.4  |                       -18.461 |              -18.705 |               -18.217 |
| AppWorld          | uniform       | DeepSeek V4 Pro | OpenAI GPT-5.4  |                        -3.763 |               -3.982 |                -3.546 |
| AppWorld          | tightest_pair | Claude 4.7      | DeepSeek V4 Pro |                       -12.93  |              -13.223 |               -12.642 |
| AppWorld          | tightest_pair | Claude 4.7      | OpenAI GPT-5.4  |                       -14.144 |              -14.36  |               -13.931 |
| AppWorld          | tightest_pair | DeepSeek V4 Pro | OpenAI GPT-5.4  |                        -1.214 |               -1.373 |                -1.06  |
| MiniWoB++         | uniform       | Claude 4.7      | DeepSeek V4 Pro |                         3.855 |                3.635 |                 4.071 |
| MiniWoB++         | uniform       | Claude 4.7      | OpenAI GPT-5.4  |                         3.26  |                2.968 |                 3.55  |
| MiniWoB++         | uniform       | DeepSeek V4 Pro | OpenAI GPT-5.4  |                        -0.595 |               -0.923 |                -0.26  |
| MiniWoB++         | tightest_pair | Claude 4.7      | DeepSeek V4 Pro |                         0.218 |                0.003 |                 0.437 |
| MiniWoB++         | tightest_pair | Claude 4.7      | OpenAI GPT-5.4  |                         1.399 |                1.172 |                 1.628 |
| MiniWoB++         | tightest_pair | DeepSeek V4 Pro | OpenAI GPT-5.4  |                         1.181 |                0.999 |                 1.365 |
| tau3-bench retail | uniform       | Claude 4.7      | DeepSeek V4 Pro |                        -8.24  |               -8.376 |                -8.107 |
| tau3-bench retail | uniform       | Claude 4.7      | OpenAI GPT-5.4  |                       -10.565 |              -10.7   |               -10.43  |
| tau3-bench retail | uniform       | DeepSeek V4 Pro | OpenAI GPT-5.4  |                        -2.325 |               -2.457 |                -2.196 |
| tau3-bench retail | tightest_pair | Claude 4.7      | DeepSeek V4 Pro |                        -1.319 |               -1.426 |                -1.21  |
| tau3-bench retail | tightest_pair | Claude 4.7      | OpenAI GPT-5.4  |                        -6.112 |               -6.245 |                -5.977 |
| tau3-bench retail | tightest_pair | DeepSeek V4 Pro | OpenAI GPT-5.4  |                        -4.793 |               -4.88  |                -4.702 |

## Interpretation and limits

1. The results should be described as evidence about acquisition heuristics under a controlled aggregate-consistent reconstruction, not as validation on task-level benchmark records.
2. Shared leader is not the optimizer of the mathematical shared-leader certificate; it is a heuristic reveal policy.
3. A confidence interval excluding zero is descriptive evidence of a nonzero Monte Carlo mean contrast under the assumed simulation, not proof of general superiority. No multiplicity adjustment is applied.
4. Check savings are counts of revealed synthetic records; each reveal is assigned unit cost. The analysis does not model heterogeneous annotation, tool-call, or evaluator costs.
5. Practical magnitude should be read alongside intervals and baseline checks, especially when differences are fractions of a check or most replicates are ties.

## Output files

- `condition_level_paired_estimates_5000.csv`
- `overall_stratified_policy_effects.csv`
- `policy_x_masking_interactions.csv`
- `policy_x_margin_interactions.csv`
- `policy_x_candidate_interactions.csv`
- `candidate_heterogeneity_ranges.csv`
- `condition_sign_summary.csv`
