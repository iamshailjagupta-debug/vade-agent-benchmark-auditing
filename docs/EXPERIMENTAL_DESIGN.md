# VADE corrected simulation: design and claim boundary

## Estimand
For each fixed benchmark aggregate panel, masking mechanism, margin and hypothetical candidate, estimate the Monte Carlo distribution of the number of additional evidence reveals required by each acquisition heuristic to classify the candidate's joint strict-lead claim.

## Unit of replication
A mask replicate is generated once per benchmark and masking mechanism. The same masked pseudo-records and record priorities are reused for every candidate, margin and policy. This is the pairing unit for policy comparisons.

## Important distinction
The source provides model-level aggregate P/F/U counts, not task-level labels. The pseudo-record representation is exchangeable by construction. The simulation therefore evaluates policy behavior under an aggregate-consistent synthetic construction, not under recovered original task sequences.

## Original unknowns
Original U slots are represented as `None` in both observed labels and truth. They are never added to the revealable set. Additional masking is performed only among P/F slots. This preserves the distinction between pre-existing unknown evidence and simulated acquisition delay.

## Policy comparison
The shared-leader heuristic focuses on candidate evidence when multiple pairwise claims remain open. This is conceptually motivated by shared evidence reuse but is not an implementation of the exact shared-leader certificate optimization. The manuscript must use the term "shared-leader heuristic" for these simulation results.

## Statistical interpretation
The paired bootstrap intervals summarize Monte Carlo variability over the 1,000 mask replicates conditional on each aggregate panel and synthetic masking mechanism. They do not support population-level claims about all benchmarks, agents or deployment settings.


## Updated paired uncertainty analysis

The 96 condition-level paired comparisons use 5,000 percentile-bootstrap repetitions with seed 20261219. The separate interaction analysis averages masking and margin contrasts while preserving the paired replicate structure: margin and candidate contrasts reuse the same mask replicate; masking-mechanism strata are resampled independently because their replicate seeds differ. Intervals are exploratory, conditional on aggregate inputs, and unadjusted for multiplicity.


## Ex-post outcome-informed lower bound

For each replicate whose exhaustive revelation reaches a supported or excluded terminal classification, the package computes the minimum number of revealable synthetic labels that would have sufficed to reach that same classification if the hidden values were known in advance. For a supported joint lead, the bound uses shared candidate passes and rival-specific failures. For an excluded joint claim, it takes the least number of candidate failures and rival passes needed to exclude at least one rival comparison. The bound is not defined for open-unresolvable cases. Because it uses hidden outcomes, it is a clairvoyant hindsight benchmark—not an implementable acquisition policy, an expected audit cost, or policy regret under an online information constraint.
