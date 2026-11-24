#!/usr/bin/env python3
"""Apply independently supplied reviewer consensus to semantic fields in the DVC pipeline.

This is the human-in-the-loop stop of the pipeline: the stage runs only once the ratings file
exists and is a complete review of the form written by semantic_review_template; otherwise it
stops with a HUMAN REVIEW REQUIRED message and writes nothing.
Reads the existing assembled email matrix and 828 original reviewer records. Enforces
exactly 23 semantic descriptors over 36 emails and matching original source labels.
Emits the final email matrix, feature-level agreement, and non-destructive change log.
Independent historical recording of A and B is a study-design fact that requires
support from original research records, not something computational validation proves.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

ORDINAL = [
    'sem_organizational_relevance_final',
    'sem_routine_workflow_mimicry_final',
    'sem_personalization_final',
    'sem_contextual_plausibility_final',
    'sem_action_specificity_final',
    'sem_consequence_severity_final',
    'sem_urgency_final',
    'sem_promotional_style_final',
    'sem_internal_communication_cues_final',
    'sem_employment_relevance_final',
    'sem_security_relevance_final',
    'sem_financial_relevance_final',
]
BINARY = [
    'sem_pp_authority_final',
    'sem_pp_commitment_consistency_final',
    'sem_pp_liking_final',
    'sem_pp_reciprocity_final',
    'sem_pp_scarcity_final',
    'sem_pp_social_proof_final',
    'sem_et_anger_final',
    'sem_et_fear_final',
    'sem_et_happiness_final',
    'sem_et_surprise_final',
]
SENTIMENT = 'sem_sentiment_final'
FEATURES = ORDINAL + BINARY + [SENTIMENT]
DOMAINS = {f: set(map(str, range(5))) for f in ORDINAL}
DOMAINS.update({f: {'0', '1'} for f in BINARY})
DOMAINS[SENTIMENT] = {'neg', 'neu', 'pos'}


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        if fields is None or len(fields) != len(set(fields)):
            raise ValueError(f'Missing or duplicate headers: {path}')
        records = list(reader)
    return fields, records


def write_csv(path, fields, records, crlf=False):
    with open(path, 'w', newline='', encoding='utf-8-sig') as fp:
        w = csv.DictWriter(fp, fields, lineterminator='\r\n' if crlf else '\n')
        w.writeheader()
        w.writerows(records)


HUMAN_COLUMNS = ('reviewer_a','reviewer_b','consensus')


def stop(message):
    """End the stage with an explanation; the pipeline waits here for the human review."""
    sys.exit('HUMAN REVIEW REQUIRED: ' + message)


def check_review_is_ready(template_path, ratings_path):
    """Stop, with what to do next, unless the ratings are a complete review of this template."""
    if not Path(ratings_path).exists():
        stop(f'fill reviewer_a, reviewer_b and consensus in a copy of {template_path}, save it as '
             f'{ratings_path}, then run dvc repro again.')
    _, template = read_csv(template_path)
    _, ratings = read_csv(ratings_path)
    slot = lambda r: (r.get('email_id'), r.get('feature'))
    proposals = {slot(r): (r['existing_value'], r['llm_proposal']) for r in template}
    given = {slot(r): (r.get('existing_value'), r.get('llm_proposal')) for r in ratings}
    if len(given) != len(ratings) or given.keys() != proposals.keys():
        stop(f'{ratings_path} does not have the slots of {template_path}; start again from the '
             'current template.')
    stale = sum(given[k] != proposals[k] for k in proposals)
    if stale:
        stop(f'the proposals changed: {stale} of {len(proposals)} slots in {ratings_path} differ '
             f'from {template_path}. Review again, starting from the current template.')
    pending = sum(not all((r.get(c) or '').strip() for c in HUMAN_COLUMNS) for r in ratings)
    if pending:
        stop(f'{pending} of {len(ratings)} slots in {ratings_path} still lack reviewer_a, '
             'reviewer_b or consensus.')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args):
    outpaths=[Path(args.output_emails),Path(args.agreement),Path(args.per_feature),Path(args.changes)]
    if len(set(map(str,outpaths))) != len(outpaths):
        raise ValueError('Each output path must be unique')
    for p in outpaths:
        if p.resolve() in (Path(args.source_emails).resolve(),Path(args.ratings).resolve()):
            raise ValueError('Will not overwrite an input file')
        p.parent.mkdir(parents=True, exist_ok=True)

    check_review_is_ready(args.template, args.ratings)
    fields, emails = read_csv(args.source_emails)
    rfields, ratings = read_csv(args.ratings)
    required={'email_id','feature','existing_value','llm_proposal','reviewer_a','reviewer_b','consensus'}
    if not required.issubset(set(rfields)):
        raise ValueError('Missing required reviewer-record columns')
    if len(fields)!=143 or len(emails)!=36 or 'id' not in fields:
        raise ValueError(f'Source matrix should be 36 rows x 143 columns; got {len(emails)} x {len(fields)}')
    if any(f not in fields for f in FEATURES):
        raise ValueError('Not all 23 expected semantic features occur in the source matrix')
    if len(ratings)!=828:
        raise ValueError(f'Expected 828 reviewer records, found {len(ratings)}')
    email_map={e['id']:e for e in emails}
    if len(email_map)!=36 or set(email_map)!=set(map(str,range(1,37))):
        raise ValueError('Source file must contain unique email IDs 1–36')
    rated={}
    for r in ratings:
        k=(r['email_id'],r['feature'])
        if k in rated: raise ValueError(f'Duplicate review record: {k}')
        if k[0] not in email_map or k[1] not in DOMAINS:
            raise ValueError(f'Unrecognized email/feature key: {k}')
        for col in ('existing_value','llm_proposal','reviewer_a','reviewer_b','consensus'):
            # NA marks a value a reviewer judged unobservable; it is never a valid consensus
            allowed = DOMAINS[k[1]] | ({'NA'} if col in ('reviewer_a','reviewer_b') else set())
            if r[col] not in allowed:
                raise ValueError(f'Out-of-domain or missing {col} for {k}: {r[col]!r}')
        if r['llm_proposal']!=r['existing_value']:
            raise ValueError(f'LLM proposal and original label disagree for {k}; verify source provenance')
        if r['existing_value']!=email_map[k[0]][k[1]]:
            raise ValueError(f'Original {k} differs from the assembled DVC source matrix. ' +
                             f"Workbook: {r['existing_value']!r}, source: {email_map[k[0]][k[1]]!r}; " +
                             'check dataset version and original votes before updating.')
        if r['consensus'] not in (r['reviewer_a'],r['reviewer_b']):
            raise ValueError(f'Consensus differs from both ratings for {k}; requires separate documented adjudication')
        rated[k]=r
    expected={(str(i),f) for i in range(1,37) for f in FEATURES}
    if set(rated)!=expected:
        raise ValueError('Reviewer grid does not cover exactly 36 emails × 23 features')

    comparisons=0;agreements=0;per=[]
    for feat in FEATURES:
        pairs=[(rated[(str(i),feat)]['reviewer_a'],rated[(str(i),feat)]['reviewer_b']) for i in range(1,37)]
        # A pair with an unobservable (NA) rating is excluded from agreement and kappa, and counted
        comparable=[(x,y) for x,y in pairs if 'NA' not in (x,y)]
        a=[x for x,_ in comparable]
        b=[y for _,y in comparable]
        n=sum(x==y for x,y in comparable)
        comparisons+=len(comparable);agreements+=n
        k=float('nan')
        if comparable:
            if feat in ORDINAL:
                k=cohen_kappa_score(list(map(int,a)),list(map(int,b)),labels=list(range(5)),weights='quadratic')
            else:
                k=cohen_kappa_score(a,b,labels=sorted(DOMAINS[feat]))
        per.append(dict(feature=feat,weighting='quadratic' if feat in ORDINAL else 'unweighted',
                        n_double_rated=36,n_comparable=len(comparable),n_excluded_na=36-len(comparable),
                        exact_agreement=round(n/len(comparable),8) if comparable else '',
                        disagreements=len(comparable)-n,
                        cohens_kappa=round(float(k),8) if math.isfinite(k) else '',
                        status='ESTIMABLE' if math.isfinite(k) else 'UNDEFINED'))
    estimable=[r['cohens_kappa'] for r in per if r['cohens_kappa']!='']
    summary={
        'scope':'23 independently supplied semantic descriptor ratings',
        'n_emails':36,'n_descriptors':23,'n_double_rated_pairs':828,
        'n_agreements':agreements,'n_disagreements':comparisons-agreements,
        'exact_agreement':agreements/comparisons,
        'n_estimable_coefficients':len(estimable),
        'median_per_feature_cohens_kappa':float(np.median(estimable)) if estimable else None,
        'q1':float(np.quantile(estimable,0.25)) if estimable else None,
        'q3':float(np.quantile(estimable,0.75)) if estimable else None,
        'weights':'quadratic for 12 ordinal fields; unweighted for 10 binary and one nominal field',
        'individual_adjudication_rationale_records_complete':False,
        'historical_independence_requires_external_research_evidence':True,
        'sha256_source_emails':digest(args.source_emails),
        'sha256_review_records':digest(args.ratings),
    }
    # Keep 120 other data fields byte-equivalent after CSV parsing; retain original column order.
    revised=[];changes=[]
    for src in emails:
        out=src.copy()
        for feat in FEATURES:
            new=rated[(src['id'],feat)]['consensus']
            old=src[feat]
            if old!=new:
                changes.append({'email_id':src['id'],'feature':feat,'original_value':old,
                                'adjudicated_value':new})
            out[feat]=new
        revised.append(out)
    other=[f for f in fields if f not in FEATURES]
    assert all(all(x[f]==y[f] for f in other) for x,y in zip(emails,revised))
    summary['n_changed_semantic_cells']=len(changes)
    write_csv(args.output_emails,fields,revised,crlf=True)
    write_csv(args.changes,['email_id','feature','original_value','adjudicated_value'],changes)
    write_csv(args.per_feature,list(per[0]),per)
    with open(args.agreement,'w',encoding='utf-8') as f:json.dump(summary,f,indent=2)
    print(json.dumps({'changed_cells':len(changes),'agreement':round(summary['exact_agreement'],6),
                      'median_kappa':round(summary['median_per_feature_cohens_kappa'],6)},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-emails',required=True)
    p.add_argument('--template',required=True,help='Blank review form written by semantic_review_template')
    p.add_argument('--ratings',required=True)
    p.add_argument('--output-emails',required=True)
    p.add_argument('--agreement',required=True)
    p.add_argument('--per-feature',required=True)
    p.add_argument('--changes',required=True)
    run(p.parse_args())
