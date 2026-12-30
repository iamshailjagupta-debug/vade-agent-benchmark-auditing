# Revision summary following reviewer feedback

1. **Certificate-complexity positioning:** Added a direct definition of the ranking predicate and relative favorable certificate, and distinguished VADE certificate cardinalities from worst-case certificate complexity, decision-tree depth, and expected query complexity.
2. **Shared-leader structure:** Added a discrete-convex proposition. The forward difference is `1 - #{j: q_j > x}`; the unconstrained minimizer interval is bounded by the two largest rival requirements, and feasibility projects that interval onto the admissible candidate-pass interval. This yields an O(J) optimizer.
3. **Certificate versus acquisition cost:** Added a separate expected-cost formulation and stated that aggregate P/F/U counts do not identify the unresolved-outcome distribution needed to estimate expected acquisition cost.
4. **Oracle-informed baseline:** Added a hindsight lower bound for the minimum number of synthetic reveals needed to reach the same supported/excluded terminal classification. It uses hidden outcomes and is explicitly not a deployable policy or expected-cost estimate.
5. **Statistical interpretation:** Retained paired 5,000-repetition Monte Carlo intervals, reported direction counts separately from interval classifications, and stated that interactions are exploratory and unadjusted for multiplicity.
6. **Validity and scope:** Expanded limitations on aggregate pseudo-records, synthetic masking, permanently unresolved original unknowns, unit reveal costs, binary outcomes, and common-cause evaluator defects. Added a prospective blinded task-level adjudication design.
7. **Reproducibility:** Added a closed-form-versus-brute-force test, oracle-bound tests, and refreshed validation outputs. The current package has 10 passing tests and a passing structural validator.

The work remains a finite-batch perspective and illustrative reconstruction. It does not claim real-world audit-time savings, task-level external validity, or globally optimal adaptive acquisition.
