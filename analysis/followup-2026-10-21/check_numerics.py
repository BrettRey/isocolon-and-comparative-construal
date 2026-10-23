#!/usr/bin/env python3
"""Read-only numerical audit. Writes aggregate diagnostics beside this script.

Run from the project root with the dependency versions recorded in results.json.
No manuscript, production script, published figure, or source table is rewritten.
Only the public GUM/GENTLE score table is read; no corpus text is loaded.
"""
from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd
import scipy
import statsmodels
import statsmodels.api as sm
from statsmodels.stats.sandwich_covariance import cov_cluster

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / f'{name}.py')
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


robust = module('fit_robustness_checks')
observed = module('fit_observed_isocolon')
genre = module('genre_sensitivity')
scorer = module('score_gum_isocolon')


def bases(x):
    q, _ = np.linalg.qr(x, mode='reduced')
    u, s, _ = np.linalg.svd(x, full_matrices=False)
    tol = np.finfo(float).eps * max(x.shape) * s[0]
    rank = int(np.sum(s > tol))
    return q, u[:, :rank], rank, float(tol), s


def fit_basis(q, target, y, docs):
    tr = target - q @ (q.T @ target)
    yr = y - q @ (q.T @ y)
    denom = float(tr @ tr)
    n, k = len(target), q.shape[1] + 1
    if denom <= 1e-8 or n <= k:
        return None
    estimate = float(tr @ yr / denom)
    resid = yr - tr * estimate
    se = float(np.sqrt((resid @ resid) / (n-k) / denom))
    codes, names = pd.factorize(docs, sort=False)
    sums = np.bincount(codes, weights=tr * resid)
    g = len(names)
    correction = g / (g-1) * (n-1) / (n-k) if g > 1 else 1.0
    cluster_se = float(np.sqrt(correction * (sums @ sums) / denom**2))
    return dict(estimate=estimate, se=se, cluster_se=cluster_se,
                ci_low=estimate-1.96*se, ci_high=estimate+1.96*se,
                cluster_ci_low=estimate-1.96*cluster_se,
                cluster_ci_high=estimate+1.96*cluster_se,
                df=n-k, target_residual_ss=denom)


def synthetic_checks():
    rng = np.random.default_rng(20261021)
    n = 240
    docs = np.repeat(np.arange(12), 20)
    target = rng.binomial(1, .4, n).astype(float)
    frame = pd.DataFrame({
        'doc': [f'd{d:02d}' for d in docs],
        'genre': np.where(docs < 6, 'synthetic_a', 'synthetic_b'),
        'orig_label': np.where(target, 'joint-list', 'explanation-evidence'),
        'rel_type': np.where(rng.binomial(1, .5, n), 'explicit', 'implicit'),
        'same_sentence': rng.binomial(1, .7, n),
        'unit1_ends_colon': rng.binomial(1, .2, n),
        'unit1_ends_semicolon': rng.binomial(1, .15, n),
        'word_len_1': rng.integers(2, 35, n),
        'word_len_2': rng.integers(2, 35, n),
    })
    # A mathematical linear-model check, not a bounded linguistic generator.
    y = (.25 + .04*target + rng.normal(0, .04, n)
         + rng.normal(0, .03, 12)[docs]
         + .02*frame['rel_type'].eq('explicit').to_numpy())
    frame['isocolon_score'] = y
    records, summary = [], []
    for name in ['full_rank', 'constant_and_redundant']:
        f = frame.copy()
        if name == 'constant_and_redundant':
            f['same_sentence'] = 1
            f['unit1_ends_colon'] = 0
            f['unit1_ends_semicolon'] = 0
        for draw in range(31):
            order = np.arange(n) if draw == 0 else rng.permutation(n)
            ff, tt = f.iloc[order].copy(), target[order]
            yy = ff['isocolon_score'].to_numpy()
            x = robust.controls(ff)
            q, u, rank, _, _ = bases(x)
            old = robust.fit_residualized(ff, tt, 'isocolon_score')
            old2 = observed.fit_one(ff, 'joint_list', 'isocolon_score')
            ref = fit_basis(u, tt, yy, ff['doc'])
            design = np.column_stack([tt, x])
            beta, _, full_rank, _ = np.linalg.lstsq(design, yy, rcond=None)
            assert abs(ref['estimate'] - beta[0]) < 1e-10
            assert abs(old['estimate'] - old2['adjusted_estimate']) < 1e-10
            assert abs(old['estimate'] - fit_basis(q, tt, yy, ff['doc'])['estimate']) < 1e-10
            # Independently check cluster sandwich; apply correction using rank.
            if draw == 0:
                sm_fit = sm.OLS(yy, design).fit()
                cov0 = cov_cluster(sm_fit, ff['doc'].to_numpy(), use_correction=False)
                correction = 12/11 * (n-1)/(n-full_rank)
                assert abs(ref['cluster_se'] - np.sqrt(cov0[0,0]*correction)) < 1e-10
            records.append(dict(scenario=name, permutation=draw, n=n,
                                control_columns=x.shape[1], control_rank=rank,
                                existing_estimate_points=100*old['estimate'],
                                svd_estimate_points=100*ref['estimate'],
                                lstsq_estimate_points=100*float(beta[0]),
                                existing_cluster_se_points=100*old['cluster_se'],
                                svd_cluster_se_points=100*ref['cluster_se']))
        group = [r for r in records if r['scenario']==name]
        summary.append(dict(scenario=name, n=n, permutations=30,
                            control_columns=group[0]['control_columns'],
                            control_rank=group[0]['control_rank'],
                            existing_min_points=min(r['existing_estimate_points'] for r in group),
                            existing_max_points=max(r['existing_estimate_points'] for r in group),
                            reference_min_points=min(r['svd_estimate_points'] for r in group),
                            reference_max_points=max(r['svd_estimate_points'] for r in group)))
    pd.DataFrame(records).to_csv(OUT/'synthetic-row-order.tsv', sep='\t', index=False)
    return summary


def load_scores():
    # Deliberately exclude unit1_text, unit2_text, and source text files.
    cols = ['doc','collection','genre','orig_label','rel_type','same_sentence',
            'unit1_ends_colon','unit1_ends_semicolon','word_len_1','word_len_2',
            'unit1_toks','unit2_toks','word_token_balance','length_score',
            'syntax_score','lexical_score','isocolon_score','has_gold_syn_prl']
    return pd.read_csv(ROOT/'data/derived/gum_erst_adjacent_isocolon_scores.tsv',
                       sep='\t', usecols=cols)


def robustness_subset(frame, check):
    f = frame
    if check.startswith('gum_only'):
        f = f[f['collection'].eq('GUM')]
    if check.startswith('continuous_spans_only'):
        f = robust.continuous_spans(f)
    if 'coordination_matched' in check:
        f = f[f['orig_label'].str.startswith('joint-')]
    if 'adversative_matched' in check:
        f = f[f['orig_label'].str.startswith('adversative-')]
    return f.copy()


def labels_for(name):
    if name in robust.TARGETS:
        return robust.TARGETS[name]
    return {
        'joint_list_vs_other_joint': {'joint-list'},
        'joint_disjunction_vs_other_joint': {'joint-disjunction'},
        'joint_list_or_disjunction_vs_other_joint': {'joint-list','joint-disjunction'},
        'adversative_contrast_vs_other_adversative': {'adversative-contrast'},
        'adversative_antithesis_vs_other_adversative': {'adversative-antithesis'},
    }[name]


def observed_checks(frame):
    designs, comparisons, direct_checks = [], [], []
    tables = {
        'robustness': pd.read_csv(ROOT/'data/derived/robustness_checks.tsv', sep='\t'),
        'observed': pd.read_csv(ROOT/'data/derived/observed_isocolon_effects.tsv', sep='\t'),
        'genre': pd.read_csv(ROOT/'data/derived/genre_sensitivity_effects.tsv', sep='\t'),
    }
    for family, table in tables.items():
        grouping = ['check','length_controls'] if family=='robustness' else ['subset'] if family=='observed' else ['genre']
        for key, group in table.groupby(grouping, sort=False):
            key = key if isinstance(key, tuple) else (key,)
            label, mode = str(key[0]), str(key[1]) if family=='robustness' else 'mean_max'
            if family=='robustness':
                f = robustness_subset(frame, label)
            elif family=='observed':
                f = observed.subset_frames(frame)[label].copy()
            else:
                f = frame[frame['genre'].eq(label)].copy()
            x = robust.controls(f, length_controls=mode)
            if family=='observed': assert np.array_equal(x, observed.build_controls(f))
            if family=='genre': assert np.array_equal(x, genre.build_controls(f))
            q, u, rank, tol, s = bases(x)
            designs.append(dict(family=family, subset=label, length_controls=mode,
                                n_rows=len(f), n_docs=f['doc'].nunique(),
                                n_columns=x.shape[1], rank=rank, deficiency=x.shape[1]-rank,
                                tolerance=tol, smallest_retained_singular_value=float(s[rank-1]),
                                largest_discarded_singular_value=float(s[rank]) if rank<len(s) else 0.0))
            cache = {}
            first_direct = True
            for row in group.to_dict('records'):
                name, outcome = row['target'], row.get('outcome','isocolon_score')
                target = f['orig_label'].isin(labels_for(name)).astype(float).to_numpy()
                y = f[outcome].to_numpy(dtype=float)
                old, ref = fit_basis(q,target,y,f['doc']), fit_basis(u,target,y,f['doc'])
                assert old is not None and ref is not None
                stored = row['estimate'] if family=='robustness' else row['adjusted_estimate']
                result = dict(family=family, subset=label, target=name, outcome=outcome,
                              length_controls=mode, n_rows=len(f), n_docs=f['doc'].nunique(),
                              control_columns=x.shape[1], control_rank=rank,
                              stored_estimate_points=100*stored,
                              current_qr_estimate_points=100*old['estimate'],
                              svd_estimate_points=100*ref['estimate'],
                              qr_minus_svd_points=100*(old['estimate']-ref['estimate']),
                              stored_minus_svd_points=100*(stored-ref['estimate']))
                for method, fit in [('current_qr',old),('svd',ref)]:
                    for field in ['se','ci_low','ci_high','cluster_se','cluster_ci_low','cluster_ci_high']:
                        result[f'{method}_{field}_points'] = 100*fit[field]
                comparisons.append(result)
                # One direct full-design solve per group, plus every main composite
                # target, verifies the independently implemented SVD partial fit.
                if first_direct or (family=='robustness' and label=='document_clustered' and outcome=='isocolon_score'):
                    design = np.column_stack([target,x])
                    beta, _, full_rank, _ = np.linalg.lstsq(design,y,rcond=None)
                    error = abs(float(beta[0])-ref['estimate'])
                    assert error < 1e-9, (family,label,name,outcome,error)
                    assert full_rank==rank+1
                    direct_checks.append(dict(family=family, subset=label,target=name,outcome=outcome,
                                              full_rank=int(full_rank),coefficient_error=error))
                    first_direct = False
            print(f'{family}/{label}/{mode}: rank {rank}/{x.shape[1]}, {len(group)} estimates',flush=True)
    pd.DataFrame(designs).to_csv(OUT/'actual-design-ranks.tsv',sep='\t',index=False)
    pd.DataFrame(comparisons).to_csv(OUT/'estimate-comparisons.tsv',sep='\t',index=False)
    pd.DataFrame(direct_checks).to_csv(OUT/'independent-lstsq-checks.tsv',sep='\t',index=False)
    return designs, comparisons, direct_checks


def scorer_checks(frame):
    examples = []
    def score(name, words1, words2):
        toks = {}
        for i,(form,lemma,upos,xpos,dep) in enumerate(words1+words2,1):
            toks[i] = dict(form=form,lemma=lemma,upos=upos,xpos=xpos,deprel=dep,misc='_')
        row=dict(doc='synthetic',unit1_toks=f'1-{len(words1)}',
                 unit2_toks=f'{len(words1)+1}-{len(words1)+len(words2)}')
        result=scorer.score_pair(row,{'synthetic':toks},Path('/not-read'))
        keep=['word_len_1','word_len_2','word_token_balance','length_score','syntax_score',
              'lemma_sequence_similarity','content_lemma_jaccard','lexical_score','isocolon_score']
        examples.append(dict(case=name,**{k:float(result[k]) for k in keep}))
        return result
    a=[('the','the','DET','DT','det'),('cat','cat','NOUN','NN','nsubj'),('runs','run','VERB','VBZ','root')]
    b=[('a','a','DET','DT','det'),('dog','dog','NOUN','NN','nsubj'),('jumps','jump','VERB','VBZ','root')]
    c=[('the','the','DET','DT','det'),('dog','dog','NOUN','NN','nsubj'),('jumps','jump','VERB','VBZ','root')]
    exact=score('exact_repetition',a,a)
    other=score('same_syntax_different_lemmas',a,b)
    function=score('shared_function_word_only',a,c)
    reordered=score('same_lemmas_reordered',a,list(reversed(a)))
    imbalance=score('template_preserved_extra_tokens',a,a+b)
    empty=score('punctuation_only', [('.','.','PUNCT','.','punct')], [('!','!','PUNCT','.','punct')])
    assert float(exact['isocolon_score'])==1
    assert float(other['syntax_score'])==1 and float(other['lexical_score'])==0
    assert float(function['content_lemma_jaccard'])==0 and float(function['lemma_sequence_similarity'])>0
    assert float(reordered['content_lemma_jaccard'])==1 and float(reordered['lemma_sequence_similarity'])<1
    assert float(imbalance['syntax_score'])==float(imbalance['word_token_balance'])==.5
    seqs=[list(s) for n in range(1,6) for s in itertools.product('AB',repeat=n)]
    violations=0
    for a,b in itertools.product(seqs,repeat=2):
        violations+=scorer.edit_similarity(a,b)>min(len(a),len(b))/max(len(a),len(b))+1e-12
    assert violations==0
    # Stored component scores have four decimals, allowing ~0.0001 rounding.
    positive=(frame.word_len_1>0)&(frame.word_len_2>0)
    ratio=np.minimum(frame.word_len_1,frame.word_len_2)/np.maximum(frame.word_len_1,frame.word_len_2)
    empirical_violations=int((frame.loc[positive,'syntax_score']-ratio[positive]>1e-4).sum())
    mu=(frame.word_len_1+frame.word_len_2)/2
    maximum=np.maximum(frame.word_len_1,frame.word_len_2)
    error=float(np.max(np.abs(ratio[positive]-(2*mu[positive]/maximum[positive]-1))))
    reconstructed=.4*frame.length_score+.45*frame.syntax_score+.15*frame.lexical_score
    pd.DataFrame(examples).to_csv(OUT/'synthetic-score-checks.tsv',sep='\t',index=False)
    return dict(exhaustive_sequence_pairs=len(seqs)**2,exhaustive_ceiling_violations=violations,
                observed_positive_word_length_pairs=int(positive.sum()),
                observed_empty_word_spans=int((~positive).sum()),
                observed_ceiling_violations=empirical_violations,
                token_balance_identity_max_error=error,
                stored_composite_rounding_max_error=float(np.max(np.abs(reconstructed-frame.isocolon_score))),
                syn_prl_flag_count=int(frame.has_gold_syn_prl.sum()),
                function_word_example=examples[2],empty_span_example=examples[-1])


def main():
    print('Synthetic implementation checks',flush=True)
    synth=synthetic_checks()
    print(json.dumps(synth,indent=2),flush=True)
    frame=load_scores()
    print(f'Actual numeric data: {len(frame)} pairs, {frame.doc.nunique()} documents',flush=True)
    designs,comparisons,direct=observed_checks(frame)
    scores=scorer_checks(frame)
    result=dict(versions=dict(python=sys.version,numpy=np.__version__,pandas=pd.__version__,
                              scipy=scipy.__version__,statsmodels=statsmodels.__version__,platform=platform.platform()),
                seed=20261021,synthetic=synth,
                n_designs=len(designs),n_rank_deficient_designs=sum(d['deficiency']>0 for d in designs),
                n_estimates=len(comparisons),n_independent_lstsq_checks=len(direct),
                max_lstsq_error=max(d['coefficient_error'] for d in direct),
                scorer=scores,
                source_hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in [ROOT/'data/derived/gum_erst_adjacent_isocolon_scores.tsv',
                                         ROOT/'scripts/fit_robustness_checks.py',ROOT/'scripts/score_gum_isocolon.py']})
    (OUT/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('All diagnostic consistency assertions passed. See results.json.',flush=True)


if __name__=='__main__':
    main()
