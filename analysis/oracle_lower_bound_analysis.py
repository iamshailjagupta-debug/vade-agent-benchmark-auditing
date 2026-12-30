"""Summarize heuristics against an ex-post oracle-informed reveal lower bound.
Monte Carlo SEs are computed on mask-replicate means after preserving the common
mask structure across candidates and margins. This is not an implementable policy.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'analysis'
BASE = ROOT / 'outputs'
raw = pd.read_csv(BASE / 'reconstructed_simulation_runs.csv')
required = {'benchmark','masking','margin','mask_id','policy','candidate','checks','oracle_min_checks','oracle_gap_checks','oracle_applicable'}
if not required.issubset(raw.columns):
    raise ValueError(f'Missing columns: {sorted(required-set(raw.columns))}')

# Condition-level descriptive values (1000 paired mask replicates per cell).
condition_rows=[]
for keys,g in raw.groupby(['benchmark','masking','margin','candidate','policy'],sort=True):
    valid=g[g.oracle_applicable]
    condition_rows.append({
      'benchmark':keys[0],'masking':keys[1],'margin':keys[2],'candidate':keys[3],'policy':keys[4],
      'n_resolvable_masks':len(valid),
      'mean_policy_checks':float(valid.checks.mean()) if len(valid) else np.nan,
      'mean_oracle_min_checks':float(valid.oracle_min_checks.mean()) if len(valid) else np.nan,
      'mean_excess_checks_vs_oracle':float(valid.oracle_gap_checks.mean()) if len(valid) else np.nan,
      'oracle_attainment_rate':float((valid.checks==valid.oracle_min_checks).mean()) if len(valid) else np.nan,
    })
condition=pd.DataFrame(condition_rows)
condition.to_csv(OUT/'oracle_lower_bound_summary.csv',index=False)

# Equal-weight benchmark-level summary. A mask replicate is first averaged across
# its candidate x margin cells, retaining within-replicate dependence. The two
# masking mechanisms use independent seeds and are then given equal weight.
overall_rows=[]
for benchmark in sorted(raw.benchmark.unique()):
    candidates=sorted(raw.loc[raw.benchmark==benchmark,'candidate'].unique())
    columns=pd.MultiIndex.from_product([candidates,[0.0,0.05]],names=['candidate','margin'])
    for policy in ['uniform','tightest_pair','shared_leader']:
        gap_means=[]; att_means=[]; gap_ses=[]; att_ses=[]; n_reps=[]; n_cells=0; n_eligible=0
        for masking in ['uniform','pass_weighted']:
            sub=raw[(raw.benchmark==benchmark)&(raw.masking==masking)&(raw.policy==policy)]
            gap=sub.pivot(index='mask_id',columns=['candidate','margin'],values='oracle_gap_checks').reindex(index=range(1000),columns=columns).to_numpy(float)
            gap[gap < 0] = np.nan
            att=(sub.assign(_att=(sub.checks==sub.oracle_min_checks).where(sub.oracle_applicable))
                 .pivot(index='mask_id',columns=['candidate','margin'],values='_att')
                 .reindex(index=range(1000),columns=columns).to_numpy(float))
            valid_cols=~np.isnan(gap).all(axis=0)
            n_cells += int(valid_cols.sum())
            gap=gap[:,valid_cols]; att=att[:,valid_cols]
            n_eligible += int(np.isfinite(gap).sum())
            # One paired replicate-level mean, averaging its applicable candidate-margin cells.
            gap_rep=np.array([np.nanmean(row) if np.isfinite(row).any() else np.nan for row in gap])
            att_rep=np.array([np.nanmean(row) if np.isfinite(row).any() else np.nan for row in att])
            gap_rep=gap_rep[np.isfinite(gap_rep)]; att_rep=att_rep[np.isfinite(att_rep)]
            gap_means.append(float(gap_rep.mean())); att_means.append(float(att_rep.mean()))
            gap_ses.append(float(gap_rep.std(ddof=1)/np.sqrt(len(gap_rep))) if len(gap_rep)>1 else 0.0)
            att_ses.append(float(att_rep.std(ddof=1)/np.sqrt(len(att_rep))) if len(att_rep)>1 else 0.0)
            n_reps.append(min(len(gap_rep),len(att_rep)))
        point=float(np.mean(gap_means)); attainment=float(np.mean(att_means))
        gap_se=0.5*np.sqrt(sum(x*x for x in gap_ses))
        att_se=0.5*np.sqrt(sum(x*x for x in att_ses))
        overall_rows.append({
          'benchmark':benchmark,'policy':policy,
          'mean_excess_checks_vs_oracle_equal_weighted':point,
          'monte_carlo_95ci_low_excess':point-1.96*gap_se,
          'monte_carlo_95ci_high_excess':point+1.96*gap_se,
          'oracle_attainment_rate_equal_weighted':attainment,
          'monte_carlo_95ci_low_attainment':max(0.0,attainment-1.96*att_se),
          'monte_carlo_95ci_high_attainment':min(1.0,attainment+1.96*att_se),
          'eligible_mask_replicate_cells':n_eligible,
          'candidate_margin_cells_with_applicable_oracle':n_cells,
          'mask_replicates_per_masking':1000,
        })
overall=pd.DataFrame(overall_rows)
overall.to_csv(OUT/'oracle_lower_bound_overall.csv',index=False)

manifest_path=ROOT/'data'/'seed_manifest.json'
manifest=json.loads(manifest_path.read_text())
manifest['oracle_lower_bound']='ex-post, outcome-informed minimum reveal count to reach the same supported/excluded terminal classification; undefined for open_unresolvable; not an implementable policy'
manifest['oracle_lower_bound_uncertainty']='normal Monte Carlo intervals over replicate-level means; common candidate/margin dependence preserved within mask replicates; two masking strata equally weighted'
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')

print('Oracle lower-bound analysis: PASS')
print(f'Condition rows: {len(condition)}')
print(f'Benchmark-policy rows: {len(overall)}')
print(overall.to_string(index=False))
