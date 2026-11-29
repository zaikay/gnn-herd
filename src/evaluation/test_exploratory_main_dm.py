"""EXPLORATORY two-sided test-period DM comparisons from locked origin losses."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evaluation.final_test_metrics import hac_interval
from evaluation.test_exploratory import FINAL, NEIGH, OUT, OUTCOMES, OWN
from evaluation.test_exploratory_hybrids import PERIODS
from evaluation.test_exploratory_offsets import confirmatory_hashes
from evaluation.v7_chain_evidence import candidate_test
from models.final_test_runtime import sha
from evaluation.reproduce_final import authorize

SCOPE = 'EXPLORATORY post-test'
NAME = 'exploratory_t10_main_dm.csv'
REPORT = Path('reports/experiments/test_exploratory.md')
HEADING = '## EXPLORATORY 12. Two-sided Diebold Mariano comparisons'
MARKER = '## EXPLORATORY complete outputs and provenance'
GNN, HYBRID = 'B2_real', 'combination'
PAIRS = [(HYBRID, OWN), (HYBRID, NEIGH), (GNN, OWN), (GNN, NEIGH), (HYBRID, GNN),
         (GNN, 'B2_no_graph'), (GNN, 'B2_shuffled'), (GNN, 'B2_without_base'), (NEIGH, OWN)]
GROUPS = ['all', 'low', 'medium', 'high']
KEYS = ['period', 'candidate', 'reference', 'group', 'outcome']
ABSOLUTE = ['mean_MAE_difference', 'lower95', 'upper95']
INFERENCE = ['dm_statistic', 'p_two_sided', 'status']


def read(path):
    return pd.read_csv(path, dtype={'outcome': str}, float_precision='round_trip')


def comparison(a, b, h, confidence, saved_dm=None, saved_interval=None):
    difference = a-b
    reference = b.mean()
    mean = difference.mean()
    if h >= len(a):
        inference = dict(dm_statistic=np.nan,p_two_sided=np.nan,status='undefined: DM_h must be below origins')
    elif saved_dm is None:
        result = candidate_test(a,b,h)
        inference = {col:result[col] for col in INFERENCE}
    else:
        inference = {col:saved_dm[col] for col in INFERENCE}
        np.testing.assert_allclose([a.mean(),reference],[saved_dm.candidate_loss,saved_dm.reference_loss],
                                   atol=1e-10,rtol=0)
    if saved_interval is not None:
        saved_mean,lo,hi = saved_interval[ABSOLUTE]
        np.testing.assert_allclose(mean,saved_mean,atol=1e-10,rtol=0)
    elif h < len(a):
        _,lo,hi = hac_interval(difference,h,confidence)
    else:
        lo,hi = np.nan,np.nan
    scale = -100/reference if reference > 0 else np.nan
    return dict(candidate_loss=a.mean(),reference_loss=reference,mean_MAE_difference=mean,
                lower95=lo,upper95=hi,gain_percent=scale*mean,
                gain_lower95_percent=scale*hi,gain_upper95_percent=scale*lo,**inference)


def assemble(origin, confidence, dm, intervals):
    rows = []
    for period,start,end in PERIODS:
        expected = pd.period_range(start,end,freq='M').astype(str).tolist()
        part = origin.loc[origin.origin.between(start,end)]
        for group in GROUPS:
            for outcome in OUTCOMES:
                cells = part.loc[part.group.eq(group)&part.outcome.eq(outcome)]
                wide = cells.pivot(index='origin',columns='model',values='mae').sort_index()
                if wide.index.tolist()!=expected or not np.isfinite(wide.to_numpy()).all():
                    raise ValueError(f'Invalid origin series for {period}, {group}, {outcome}')
                h = 12 if outcome=='total_12' else int(outcome)
                for candidate, reference in PAIRS:
                    key = period,candidate,reference,group,outcome
                    old_dm = dm.loc[key] if key in dm.index else None
                    old_ci = intervals.loc[key] if key in intervals.index else None
                    if old_ci is None:
                        old_ci = old_dm
                    result = comparison(wide[candidate].to_numpy(),wide[reference].to_numpy(),h,
                                        confidence,old_dm,old_ci)
                    rows.append(dict(scope=SCOPE,**dict(zip(KEYS,key)),origins=len(wide),DM_h=h,**result,
                                     dm_source=old_dm.source if old_dm is not None else 'ensemble_origin.csv.gz',
                                     interval_source=old_ci.source if old_ci is not None else 'ensemble_origin.csv.gz'))
    return pd.DataFrame(rows)


def reproduction(origin, saved, chains, confidence):
    part = origin.query("group=='all' and outcome=='1'").pivot(index='origin',columns='model',values='mae')
    baseline = part[OWN].to_numpy()
    gnn = comparison(part[GNN].to_numpy(),baseline,1,confidence)
    columns = [*ABSOLUTE,'p_two_sided']
    expected = saved.loc[('full_test',GNN,OWN,'all','1'),columns].to_numpy(dtype=float)
    actual = [gnn[col] for col in columns]
    np.testing.assert_allclose(actual,expected,atol=1e-10,rtol=0)
    np.testing.assert_array_equal([round(x,3) for x in actual[:3]]+[round(actual[3],4)],
                                  [-.170,-.278,-.063,.0033])
    hybrid = comparison(part[HYBRID].to_numpy(),baseline,1,confidence)
    a1 = chains.loc[chains.candidate_id.eq('A1')].iloc[0]
    assert (a1.candidate,a1.reference,a1.outcome,a1.metric,a1.group)==(HYBRID,OWN,'1','mae','all')
    assert hybrid['dm_statistic'] < 0
    np.testing.assert_allclose(hybrid['p_two_sided'],2*a1.p_one_sided,atol=1e-12,rtol=0)
    assert f"{hybrid['p_two_sided']:.4e}" == '1.3653e-05'
    return gnn,hybrid


def run():
    permit = authorize()
    locked = json.loads((FINAL/'complete.json').read_text())
    if permit.signature!=locked['signature']:
        raise ValueError('Final evaluation signature mismatch')
    before = confirmatory_hashes(locked)
    origin_path = FINAL/'ensemble_origin.csv.gz'
    chain_path = FINAL/'chains.csv'
    inputs = [origin_path,chain_path]
    model_path, neighbour_path, base_path = [OUT/f'exploratory_{suffix}.csv'
                                            for suffix in ['model_dm','neighbour_dm','installed_base']]
    graph_path, frozen_path = OUT/'exploratory_t06_graph_intervals.csv', FINAL/'intervals.csv'
    origin = read(origin_path)
    dm = pd.concat([read(model_path).assign(period='full_test',source=model_path.name),
                    read(neighbour_path).query("period=='test'").assign(period='full_test',source=neighbour_path.name),
                    read(base_path).assign(period='full_test',source=base_path.name)]).set_index(KEYS,verify_integrity=True)
    ci = pd.concat([read(frozen_path).assign(period='full_test',group='all',source=frozen_path.name),
                    read(graph_path).query("period!='validation'").assign(source=graph_path.name)]).set_index(KEYS,verify_integrity=True)
    inputs += [model_path,neighbour_path,base_path,graph_path,frozen_path]
    confidence = permit.spec['interval_confidence']
    gnn, hybrid = reproduction(origin,dm,read(chain_path),confidence)
    print('EXPLORATORY reproduction passed',gnn['p_two_sided'],hybrid['p_two_sided'])
    result = assemble(origin,confidence,dm,ci)
    if len(result)!=1404 or result.duplicated(KEYS).any():
        raise ValueError('Unexpected comparison grid')
    output = OUT/NAME
    result.to_csv(output,index=False)
    if before!=confirmatory_hashes(locked):
        raise ValueError('Confirmatory artifacts changed')
    report = REPORT.read_text(encoding='utf-8')
    if MARKER not in report:
        raise ValueError('Report insertion marker missing')
    text = HEADING+'\n\n'
    text += ('These results were requested after the test. The table covers nine comparisons across 13 outcomes, '
             'four area groups and three origin periods. It uses saved origin level ensemble MAE and reuses earlier '
             'DM results and graph intervals where available. The remaining cells use the frozen Bartlett HAC, HLN '
             'and Student t method. The p values are two sided and unadjusted. The intervals are pointwise.\n\n')
    text += ('The absolute difference is candidate minus reference. Negative values favour the candidate. '
             'Percentage gain uses reference minus candidate, divided by observed reference MAE. '
             'The gain bounds rescale and reverse the absolute bounds using that same observed reference. '
             'They are rescaled MAE difference intervals. At horizon 12 and for the 12-month total in each half, '
             'the horizon equals the number of origins. The means and gains are available, with undefined inference.\n\n')
    text += (f'Both reproduction checks passed. The all-area full-test horizon 1 GNN comparison against own lag boosting '
             f'gave {gnn["mean_MAE_difference"]:.3f} systems per area per month, interval '
             f'[{gnn["lower95"]:.3f}, {gnn["upper95"]:.3f}], and two-sided p={gnn["p_two_sided"]:.4f}. '
             f'For the Hybrid comparison, p={hybrid["p_two_sided"]:.4e}, twice the protocol v7 one-sided value. '
             'All 22 confirmatory artifact hashes matched before and after.\n\n')
    text += f'[EXPLORATORY combined CSV](../../data/explore/t03/test_exploratory/{NAME}) (SHA256 `{sha(output)}`).\n\n'
    text += 'Source SHA256 hashes and reuse counts are recorded in `logs/t10_analysis.log`. Generator `evaluation.test_exploratory_main_dm`.\n\n'
    if HEADING in report:
        report = report[:report.index(HEADING)] + report[report.index(MARKER):]
    from evaluation.rendering import enabled
    if enabled():
        REPORT.write_text(report.replace(MARKER,text+MARKER,1),encoding='utf-8')
    index = OUT/'index.md'
    lines = [line for line in index.read_text(encoding='utf-8').splitlines() if NAME not in line]
    lines.append(f'- EXPLORATORY [{NAME}]({NAME}). Generated by evaluation.test_exploratory_main_dm.')
    index.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    for path in [*inputs,output]:
        print(sha(path),path)
    print(len(result),'rows;',result.dm_source.ne(origin_path.name).sum(),'saved DM rows;',
          result.interval_source.ne(origin_path.name).sum(),'saved interval rows;',
          result.p_two_sided.isna().sum(),'undefined two-sided tests')


if __name__=='__main__':
    run()
