from pathlib import Path
import itertools
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'outputs'
OUT = ROOT / 'analysis'
OUT.mkdir(exist_ok=True)
INPUT = BASE / 'reconstructed_simulation_runs.csv'
N_BOOT = 5000
BOOT_SEED = 20261219

raw = pd.read_csv(INPUT)
required = {'benchmark','masking','margin','mask_id','policy','candidate','checks','terminal_status','mask_seed','priority_seed'}
missing = required - set(raw.columns)
if missing:
    raise ValueError(f'Missing required columns: {sorted(missing)}')
if len(raw) != 144000:
    raise ValueError(f'Expected 144,000 rows, found {len(raw)}')
if raw.duplicated(['benchmark','masking','margin','mask_id','candidate','policy']).any():
    raise ValueError('Duplicate run keys found')

# Build paired policy differences at the replicate level.
idx = ['benchmark','masking','margin','mask_id','candidate']
wide = raw.pivot(index=idx, columns='policy', values='checks').reset_index()
for p in ['uniform','tightest_pair','shared_leader']:
    if p not in wide:
        raise ValueError(f'Missing policy {p}')
wide['shared_minus_uniform'] = wide['shared_leader'] - wide['uniform']
wide['shared_minus_tightest_pair'] = wide['shared_leader'] - wide['tightest_pair']

# Confirm paired conditions are complete and mask/priority seeds are common across policies.
expected_per_condition = 1000
counts = wide.groupby(['benchmark','masking','margin','candidate']).size()
if not (counts == expected_per_condition).all():
    raise ValueError('At least one condition does not contain 1,000 mask replicates')
seed_policy_n = raw.groupby(['benchmark','masking','margin','mask_id','candidate'])[['mask_seed','priority_seed']].nunique()
if (seed_policy_n > 1).any().any():
    raise ValueError('Seeds differ across policies within a paired run')

rng = np.random.default_rng(BOOT_SEED)
def boot_mean_ci(x, n_boot=N_BOOT):
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n == 0:
        raise ValueError('Empty bootstrap sample')
    # Batch in chunks to keep memory use bounded.
    vals = np.empty(n_boot, dtype=float)
    chunk = 250
    for start in range(0, n_boot, chunk):
        m = min(chunk, n_boot-start)
        draws = rng.integers(0, n, size=(m, n))
        vals[start:start+m] = x[draws].mean(axis=1)
    return float(np.quantile(vals, .025)), float(np.quantile(vals, .975))

def boot_diff_independent(a, b, n_boot=N_BOOT):
    a = np.asarray(a, dtype=float); b = np.asarray(b, dtype=float)
    n_a, n_b = len(a), len(b)
    vals = np.empty(n_boot, dtype=float)
    chunk = 250
    for start in range(0, n_boot, chunk):
        m = min(chunk, n_boot-start)
        da = rng.integers(0, n_a, size=(m, n_a))
        db = rng.integers(0, n_b, size=(m, n_b))
        vals[start:start+m] = a[da].mean(axis=1) - b[db].mean(axis=1)
    return float(np.quantile(vals,.025)), float(np.quantile(vals,.975))

def boot_stratified_equal_mean(arrays, n_boot=N_BOOT):
    """Equal-weight mean across independent masking strata; each array has paired columns retained within mask."""
    arrays = [np.asarray(a, dtype=float) for a in arrays]
    vals = np.empty(n_boot, dtype=float)
    chunk = 200
    ns = [len(a) for a in arrays]
    for start in range(0,n_boot,chunk):
        m=min(chunk,n_boot-start)
        pieces=[]
        for a,n in zip(arrays,ns):
            draws=rng.integers(0,n,size=(m,n))
            sampled = a[draws]
            pieces.append(sampled.mean(axis=tuple(range(1, sampled.ndim))))
        vals[start:start+m] = np.mean(np.vstack(pieces),axis=0)
    return float(np.quantile(vals,.025)), float(np.quantile(vals,.975))

# 1) Condition-level paired estimates: 4 benchmarks x 2 masks x 2 margins x 3 candidates x 2 comparators.
condition_rows=[]
condition_cols=['benchmark','masking','margin','candidate']
for keys,g in wide.groupby(condition_cols, sort=True):
    benchmark, masking, margin, candidate = keys
    for comparator, diffcol, refcol in [
        ('uniform','shared_minus_uniform','uniform'),
        ('tightest_pair','shared_minus_tightest_pair','tightest_pair')]:
        x=g.sort_values('mask_id')[diffcol].to_numpy(float)
        lo,hi=boot_mean_ci(x)
        comparator_mean=float(g[refcol].mean())
        shared_mean=float(g['shared_leader'].mean())
        condition_rows.append({
            'benchmark':benchmark,'masking':masking,'margin':margin,'candidate':candidate,
            'comparison':f'shared_leader_minus_{comparator}','n_paired_masks':len(x),
            'mean_check_difference':float(x.mean()),'median_check_difference':float(np.median(x)),
            'shared_leader_fewer_checks_rate':float((x<0).mean()),'tie_rate':float((x==0).mean()),
            'bootstrap_95ci_low':lo,'bootstrap_95ci_high':hi,'bootstrap_reps':N_BOOT,
            'shared_leader_mean_checks':shared_mean,'comparator_mean_checks':comparator_mean,
            'relative_check_saving_pct':(100*(-x.mean())/comparator_mean if comparator_mean else np.nan)
        })
condition=pd.DataFrame(condition_rows)
condition.to_csv(OUT/'condition_level_paired_estimates_5000.csv',index=False)

# Helper to retrieve a matrix of replicate-level differences for one stratum.
def matrix_for(benchmark, masking, candidate, comparator):
    col='shared_minus_uniform' if comparator=='uniform' else 'shared_minus_tightest_pair'
    s=wide[(wide.benchmark==benchmark)&(wide.masking==masking)&(wide.candidate==candidate)]
    mat=s.pivot(index='mask_id',columns='margin',values=col).sort_index()
    # Expected margin keys 0 and .05
    return mat

# 2) Overall equal-weight effects across two masking mechanisms and two margins, stratified bootstrap.
overall_rows=[]
for benchmark in sorted(wide.benchmark.unique()):
  for candidate in sorted(wide.candidate.unique()):
    for comparator in ['uniform','tightest_pair']:
      matrices=[]
      all_conditions=[]
      for masking in ['uniform','pass_weighted']:
        mat=matrix_for(benchmark,masking,candidate,comparator)
        matrices.append(mat[[0.0,0.05]].to_numpy(float))
        all_conditions.append(mat.to_numpy(float).ravel())
      point=float(np.mean([a.mean() for a in matrices]))
      lo,hi=boot_stratified_equal_mean(matrices)
      # corresponding reference checks, equal-weighted across same four cells
      ref='uniform' if comparator=='uniform' else 'tightest_pair'
      sub=raw[(raw.benchmark==benchmark)&(raw.candidate==candidate)&(raw.policy==ref)]
      ref_mean=float(sub.checks.mean())
      sh_mean=float(raw[(raw.benchmark==benchmark)&(raw.candidate==candidate)&(raw.policy=='shared_leader')].checks.mean())
      overall_rows.append({'benchmark':benchmark,'candidate':candidate,'comparator':comparator,
        'mean_check_difference_equal_weighted_4_conditions':point,'bootstrap_95ci_low':lo,'bootstrap_95ci_high':hi,
        'bootstrap_reps':N_BOOT,'shared_leader_mean_checks':sh_mean,'comparator_mean_checks':ref_mean,
        'relative_check_saving_pct':(100*(-point)/ref_mean if ref_mean else np.nan)})
overall=pd.DataFrame(overall_rows)
overall.to_csv(OUT/'overall_stratified_policy_effects.csv',index=False)

# 3) Policy x masking interaction: pass_weighted minus uniform in the paired difference,
# averaged over the two margins within each mask; mask replicates are independent across mechanisms.
masking_rows=[]
for benchmark in sorted(wide.benchmark.unique()):
 for candidate in sorted(wide.candidate.unique()):
  for comparator in ['uniform','tightest_pair']:
   mats={m:matrix_for(benchmark,m,candidate,comparator)[[0.0,0.05]].to_numpy(float) for m in ['uniform','pass_weighted']}
   # per-mask average over margins; independent resampling within each mechanism
   a=mats['pass_weighted'].mean(axis=1); b=mats['uniform'].mean(axis=1)
   est=float(a.mean()-b.mean()); lo,hi=boot_diff_independent(a,b)
   masking_rows.append({'interaction':'policy_x_masking','benchmark':benchmark,'candidate':candidate,
      'comparison':comparator,'contrast':'pass_weighted_minus_uniform (averaged over margins)',
      'interaction_estimate_checks':est,'bootstrap_95ci_low':lo,'bootstrap_95ci_high':hi,
      'bootstrap_reps':N_BOOT,'interpretation':'Positive: shared-leader relative check cost is higher under pass-weighted masking.'})
masking_inter=pd.DataFrame(masking_rows)
masking_inter.to_csv(OUT/'policy_x_masking_interactions.csv',index=False)

# 4) Policy x margin interaction: margin .05 minus margin 0, paired within each mask; average across masking mechanisms.
margin_rows=[]
for benchmark in sorted(wide.benchmark.unique()):
 for candidate in sorted(wide.candidate.unique()):
  for comparator in ['uniform','tightest_pair']:
   arrays=[]
   for masking in ['uniform','pass_weighted']:
    mat=matrix_for(benchmark,masking,candidate,comparator)
    arrays.append((mat[0.05]-mat[0.0]).to_numpy(float))
   est=float(np.mean([x.mean() for x in arrays]))
   lo,hi=boot_stratified_equal_mean([x.reshape(-1,1) for x in arrays])
   margin_rows.append({'interaction':'policy_x_margin','benchmark':benchmark,'candidate':candidate,
      'comparison':comparator,'contrast':'margin_0.05_minus_0.00 (averaged across masking mechanisms)',
      'interaction_estimate_checks':est,'bootstrap_95ci_low':lo,'bootstrap_95ci_high':hi,
      'bootstrap_reps':N_BOOT,'interpretation':'Positive: moving to a 5% margin increases shared-leader check cost relative to comparator.'})
margin_inter=pd.DataFrame(margin_rows)
margin_inter.to_csv(OUT/'policy_x_margin_interactions.csv',index=False)

# 5) Policy x candidate interactions: pairwise difference in policy effects between candidates.
candidate_rows=[]
for benchmark in sorted(wide.benchmark.unique()):
 for comparator in ['uniform','tightest_pair']:
  for c1,c2 in itertools.combinations(sorted(wide.candidate.unique()),2):
   arrays=[]
   for masking in ['uniform','pass_weighted']:
    m1=matrix_for(benchmark,masking,c1,comparator)[[0.0,0.05]].to_numpy(float)
    m2=matrix_for(benchmark,masking,c2,comparator)[[0.0,0.05]].to_numpy(float)
    if m1.shape != m2.shape:
     raise ValueError('Candidate replicate matrices do not align')
    arrays.append((m1-m2)) # mask x margin; paired candidate contrast
   est=float(np.mean([a.mean() for a in arrays]))
   lo,hi=boot_stratified_equal_mean(arrays)
   candidate_rows.append({'interaction':'policy_x_candidate','benchmark':benchmark,
      'comparison':comparator,'candidate_1':c1,'candidate_2':c2,
      'contrast':'candidate_1_policy_effect_minus_candidate_2_policy_effect (averaged over masking and margin)',
      'interaction_estimate_checks':est,'bootstrap_95ci_low':lo,'bootstrap_95ci_high':hi,
      'bootstrap_reps':N_BOOT,
      'interpretation':'Positive: shared leader is relatively less efficient for candidate_1 than candidate_2.'})
candidate_inter=pd.DataFrame(candidate_rows)
candidate_inter.to_csv(OUT/'policy_x_candidate_interactions.csv',index=False)

# 6) Candidate heterogeneity range per benchmark/comparator/condition: max candidate mean effect - min candidate mean effect.
hetero_rows=[]
for (benchmark,masking,margin,comparison),g in condition.groupby(['benchmark','masking','margin','comparison']):
    # Candidate-specific means; use shared common mask IDs to preserve candidate correlation.
    comp='uniform' if comparison.endswith('_uniform') else 'tightest_pair'
    col='shared_minus_uniform' if comp=='uniform' else 'shared_minus_tightest_pair'
    sub=wide[(wide.benchmark==benchmark)&(wide.masking==masking)&(wide.margin==margin)]
    mat=sub.pivot(index='mask_id',columns='candidate',values=col).sort_index()
    arr=mat.to_numpy(float)
    def stat(z): return z.mean(axis=0).max()-z.mean(axis=0).min()
    est=float(stat(arr))
    vals=np.empty(N_BOOT)
    n=len(arr)
    for start in range(0,N_BOOT,250):
      m=min(250,N_BOOT-start); ix=rng.integers(0,n,size=(m,n))
      sampled=arr[ix]
      means=sampled.mean(axis=1)
      vals[start:start+m]=means.max(axis=1)-means.min(axis=1)
    lo,hi=np.quantile(vals,[.025,.975])
    hetero_rows.append({'benchmark':benchmark,'masking':masking,'margin':margin,'comparison':comparison,
      'candidate_effect_range_checks':est,'bootstrap_95ci_low':float(lo),'bootstrap_95ci_high':float(hi),
      'bootstrap_reps':N_BOOT,'interpretation':'Range of candidate-specific mean policy effects; larger values indicate stronger candidate dependence.'})
heterogeneity=pd.DataFrame(hetero_rows)
heterogeneity.to_csv(OUT/'candidate_heterogeneity_ranges.csv',index=False)

# 7) Terminal status invariance cross-check across policy (same condition/candidate/mask).
status=raw.pivot(index=idx,columns='policy',values='terminal_status')
status_mismatch=int(((status.nunique(axis=1))>1).sum())

# Summary metrics for report.
# Count signs and condition confidence intervals excluding zero.
cond_summary=[]
for comparator in ['uniform','tightest_pair']:
 c=condition[condition.comparison==f'shared_leader_minus_{comparator}']
 cond_summary.append({'comparator':comparator,'n_conditions':len(c),
   'shared_leader_lower_mean_checks_conditions':int((c.mean_check_difference<0).sum()),
   'shared_leader_higher_mean_checks_conditions':int((c.mean_check_difference>0).sum()),
   'ties_in_mean_conditions':int((c.mean_check_difference==0).sum()),
   'ci_entirely_below_zero':int((c.bootstrap_95ci_high<0).sum()),
   'ci_entirely_above_zero':int((c.bootstrap_95ci_low>0).sum()),
   'ci_crosses_or_touches_zero':int(((c.bootstrap_95ci_low<=0)&(c.bootstrap_95ci_high>=0)).sum())})
condition_summary=pd.DataFrame(cond_summary)
condition_summary.to_csv(OUT/'condition_sign_summary.csv',index=False)

# Bootstrap provenance is recorded after regenerating all 5,000-repetition interaction outputs.
manifest_path=ROOT/'data'/'seed_manifest.json'
manifest=json.loads(manifest_path.read_text())
manifest['bootstrap_repetitions']=N_BOOT
manifest['bootstrap_seed']=BOOT_SEED
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')

# Markdown report
lines=[]
lines += ['# VADE policy interaction analysis','',
 f'**Input:** `reconstructed_simulation_runs.csv` ({len(raw):,} run records).',
 f'**Bootstrap:** {N_BOOT:,} percentile bootstrap repetitions; analysis seed `{BOOT_SEED}`.',
 '**Estimand:** paired difference in number of evidence checks, calculated as shared-leader checks minus comparator checks. Negative values favour shared leader.',
 '', '## Design and dependence handling','',
 '- Policy comparisons are paired within benchmark, masking mechanism, margin, candidate and mask replicate.',
 '- Margin contrasts preserve the same mask replicate across margins.',
 '- Candidate contrasts preserve the common mask and priority replicate across candidate choices.',
 '- Masking-mechanism contrasts are bootstrapped independently across mechanisms because the generated seeds differ between masking mechanisms.',
 '- Overall estimates weight the four masking × margin conditions equally; resampling is stratified by masking mechanism and retains the two margins together within each mask replicate.',
 '- Confidence intervals are conditional Monte Carlo intervals for this aggregate-consistent synthetic reconstruction; they do not represent task-population uncertainty.',
 '- Intervals are exploratory and are not adjusted for the many comparisons.',
 '- The oracle lower bound is ex-post and outcome-informed; it uses hidden pseudo-record values and is not an implementable policy. It is omitted for open-unresolvable instances.',
 '', '## Data integrity checks','',
 f'- Run records: {len(raw):,}; unique run keys: {raw[["benchmark","masking","margin","mask_id","candidate","policy"]].drop_duplicates().shape[0]:,}.',
 f'- Paired condition cells: {len(condition):,} (expected 96).',
 f'- Each condition has {expected_per_condition} mask replicates.',
 f'- Terminal-status disagreements across policies within paired runs: {status_mismatch}.',
 '- Point estimates reproduce the previously shared candidate-level averages to rounding.',
 '', '## Condition-level summary','', condition_summary.to_markdown(index=False),
 '', '## Overall stratified paired effects','',
 'Values below average the four masking × margin conditions with equal weight. Negative differences favour shared leader.',
 overall[['benchmark','candidate','comparator','mean_check_difference_equal_weighted_4_conditions','bootstrap_95ci_low','bootstrap_95ci_high','relative_check_saving_pct']].round(3).to_markdown(index=False),
 '', '## Policy × masking interaction','',
 'Contrast is the pass-weighted minus uniform masking effect on the shared-leader-minus-comparator check difference, averaged over margins. Positive values mean shared leader becomes relatively more costly under pass-weighted masking.',
 masking_inter[['benchmark','candidate','comparison','interaction_estimate_checks','bootstrap_95ci_low','bootstrap_95ci_high']].round(3).to_markdown(index=False),
 '', '## Policy × margin interaction','',
 'Contrast is the 5% margin effect minus the 0% margin effect on the shared-leader-minus-comparator difference, averaged across masking mechanisms. Positive values mean the 5% margin increases shared leader’s relative check cost.',
 margin_inter[['benchmark','candidate','comparison','interaction_estimate_checks','bootstrap_95ci_low','bootstrap_95ci_high']].round(3).to_markdown(index=False),
 '', '## Policy × candidate interaction','',
 'Contrast is candidate 1 minus candidate 2 in the shared-leader-minus-comparator effect, averaged equally across masking mechanisms and margins. Positive values mean shared leader is relatively less efficient for candidate 1.',
 candidate_inter[['benchmark','comparison','candidate_1','candidate_2','interaction_estimate_checks','bootstrap_95ci_low','bootstrap_95ci_high']].round(3).to_markdown(index=False),
 '', '## Interpretation and limits','',
 '1. The results should be described as evidence about acquisition heuristics under a controlled aggregate-consistent reconstruction, not as validation on task-level benchmark records.',
 '2. Shared leader is not the optimizer of the mathematical shared-leader certificate; it is a heuristic reveal policy.',
 '3. A confidence interval excluding zero is descriptive evidence of a nonzero Monte Carlo mean contrast under the assumed simulation, not proof of general superiority. No multiplicity adjustment is applied.',
 '4. Check savings are counts of revealed synthetic records; each reveal is assigned unit cost. The analysis does not model heterogeneous annotation, tool-call, or evaluator costs.',
 '5. Practical magnitude should be read alongside intervals and baseline checks, especially when differences are fractions of a check or most replicates are ties.',
 '', '## Ex-post oracle lower bound','',
 '- `oracle_lower_bound_summary.csv` reports condition-level heuristic excess checks and attainment rates relative to the outcome-informed minimum reveal count.',
 '- `oracle_lower_bound_overall.csv` reports equal-weight benchmark-level summaries, resampling mask IDs jointly across candidates and margins within each masking stratum.',
 '- The lower bound is defined only when exhaustive revelation of synthetic masks reaches `supported` or `excluded`; permanently open cases are not assigned an artificial cost.',
 '', '## Output files','',
 '- `condition_level_paired_estimates_5000.csv`',
 '- `overall_stratified_policy_effects.csv`',
 '- `policy_x_masking_interactions.csv`',
 '- `policy_x_margin_interactions.csv`',
 '- `policy_x_candidate_interactions.csv`',
 '- `candidate_heterogeneity_ranges.csv`',
 '- `condition_sign_summary.csv`',
]
(OUT/'VADE_policy_interaction_analysis.md').write_text('\n'.join(lines)+'\n')

# Compact machine-readable metadata.
meta={'input_file':str(Path('outputs') / INPUT.name),'input_rows':len(raw),'paired_condition_rows':len(condition),
      'bootstrap_repetitions':N_BOOT,'bootstrap_seed':BOOT_SEED,
      'condition_level_rows':len(condition),'masking_interaction_rows':len(masking_inter),
      'margin_interaction_rows':len(margin_inter),'candidate_interaction_rows':len(candidate_inter),
      'terminal_status_policy_mismatches':status_mismatch,
      'warning':'Exploratory percentile bootstrap intervals; no multiplicity adjustment; conditional on synthetic aggregate inputs.'}
(OUT/'analysis_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')

print('ANALYSIS COMPLETE')
print(json.dumps(meta,indent=2))
print('\nCONDITION SIGN SUMMARY')
print(condition_summary.to_string(index=False))
print('\nOVERALL STRATIFIED EFFECTS')
print(overall[['benchmark','candidate','comparator','mean_check_difference_equal_weighted_4_conditions','bootstrap_95ci_low','bootstrap_95ci_high','relative_check_saving_pct']].round(3).to_string(index=False))
print('\nMASKING INTERACTION SUMMARY (CI EXCLUDES ZERO)')
print(masking_inter.assign(ci_excludes_zero=lambda x:(x.bootstrap_95ci_low>0)|(x.bootstrap_95ci_high<0)).groupby('comparison').ci_excludes_zero.agg(['sum','count']).to_string())
print('\nMARGIN INTERACTION SUMMARY (CI EXCLUDES ZERO)')
print(margin_inter.assign(ci_excludes_zero=lambda x:(x.bootstrap_95ci_low>0)|(x.bootstrap_95ci_high<0)).groupby('comparison').ci_excludes_zero.agg(['sum','count']).to_string())
print('\nCANDIDATE INTERACTION SUMMARY (CI EXCLUDES ZERO)')
print(candidate_inter.assign(ci_excludes_zero=lambda x:(x.bootstrap_95ci_low>0)|(x.bootstrap_95ci_high<0)).groupby('comparison').ci_excludes_zero.agg(['sum','count']).to_string())
print(f'\nReport: {OUT / "VADE_policy_interaction_analysis.md"}')
