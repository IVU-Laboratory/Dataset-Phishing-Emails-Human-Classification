#!/usr/bin/env python3
"""One HITL audit for all 54 judgment-based email-feature columns.

The model's three readings are *proposals*, not three independent human raters.
Independent reviewer A/B labels and a consensus MUST be explicitly supplied.
"""
from __future__ import annotations
import argparse,csv,json,warnings,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from coded_prompts import CODED_NAMES,CATEGORICAL,BOOLEAN,COUNT
from semantic_prompts import FEATURES,DIMENSIONS,BINARY
from tools.validate_participant_join import read_table

SEMANTIC = tuple('sem_'+name+'_final' for name in FEATURES)
JUDGMENT_FIELDS = CODED_NAMES + SEMANTIC
assert len(JUDGMENT_FIELDS)==54
REVIEW_FIELDS = ('id','feature','existing_value','llm_proposal','reviewer_a','reviewer_b','consensus','evidence_note')


def canonical(name,value):
    """Return canonical CSV representation, or raise for unsupported labels."""
    val=str(value).strip()
    if val=='NA':return 'NA'  # explicitly unobservable / adjudicated missing
    if name in CODED_NAMES:
        if name in CATEGORICAL and val in CATEGORICAL[name]:return val
        if name in BOOLEAN:
            if val.casefold() in ('true','1'):return 'True'
            if val.casefold() in ('false','0'):return 'False'
        if name in COUNT:
            if val.isdigit():return str(int(val))
    elif name in SEMANTIC:
        base=name[4:-6]  # sem_..._final
        if base in DIMENSIONS and val in ('0','1','2','3','4'):return val
        if base in BINARY and val in ('0','1'):return val
        if base=='sentiment' and val in ('neg','neu','pos'):return val
    raise ValueError(f'Invalid value {val!r} for judgment feature {name}')


def valid_label(name,value):
    # Compatibility with original semantic core keys used in tests and templates.
    name=('sem_'+name+'_final') if name in FEATURES else name
    try:canonical(name,value);return True
    except ValueError:return False


def load_review(path,email_ids):
    fields,rows=read_table(path)
    needed=set(REVIEW_FIELDS)-{'existing_value','llm_proposal','evidence_note'}
    if not needed.issubset(fields):raise ValueError('Missing review headers: '+str(needed-set(fields)))
    ids=list(email_ids)
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate email IDs in reference matrix')
    expected={(rid,name) for rid in ids for name in JUDGMENT_FIELDS}
    reviewed={}
    for r in rows:
        key=(r['id'].strip(),r['feature'].strip())
        if key in reviewed:raise ValueError('Duplicate human rating slot: '+str(key))
        if key not in expected:raise ValueError('Unexpected email ID/feature in review: '+str(key))
        for col in ('reviewer_a','reviewer_b','consensus'):
            val=r[col].strip()
            if val:canonical(key[1],val)
            if val=='NA' and not (r.get('evidence_note') or '').strip():
                raise ValueError('NA needs an explicit evidence note: '+str(key))
        reviewed[key]=r
    missing=expected-set(reviewed)
    if missing:raise ValueError(f'Incomplete human review GRID: missing {len(missing)} expected rows')
    return reviewed


def calculate_report(review):
    from sklearn.metrics import cohen_kappa_score
    result={'status':'human_review_pending','judgment_features':len(JUDGMENT_FIELDS),
        'category_scores':[], 'all_labels_complete':False,
        'method':'Independent human A/B decisions before consensus. Weighted quadratic kappa for ordinal/count labels.',
        'not_model_votes':'Three same-model readings are proposals, not independent human assessors.'}
    fully=True;discordant=0;n_all=0;na_count=0
    for name in JUDGMENT_FIELDS:
        ratings=[r for (rid,n),r in review.items() if n==name]
        pre=[(r['reviewer_a'].strip(),r['reviewer_b'].strip()) for r in ratings
             if r['reviewer_a'].strip() and r['reviewer_b'].strip()]
        fully &= len(pre)==len(ratings) and all(r['consensus'].strip() for r in ratings)
        n_all+=len(pre)
        disagreements=sum(canonical(name,a)!=canonical(name,b) for a,b in pre)
        discordant+=disagreements
        valid=[(canonical(name,a),canonical(name,b)) for a,b in pre if a!='NA' and b!='NA']
        na_count += len(pre)-len(valid)
        score=None
        weighted=(name in COUNT or name.startswith('sem_') and name[4:-6] in DIMENSIONS)
        if valid:
            aa,bb=zip(*valid)
            if weighted:
                vals=list(sorted(set(int(x) for x in aa+bb)))
                labels=list(map(str,range(min(vals),max(vals)+1)))
            else:
                labels=sorted(set(aa+bb))
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                value=float(cohen_kappa_score(aa,bb,labels=labels,
                    weights='quadratic' if weighted else None))
            if value==value and abs(value)!=float('inf'):score=round(value,6)
        result['category_scores'].append({
            'feature':name,'n_double_rated':len(pre),'n_comparable':len(valid),
            'disagreements':disagreements,
            'observed_agreement':round(1-disagreements/len(pre),6) if pre else None,
            'cohens_kappa':score,'weighting':'quadratic' if weighted else 'unweighted'})
    result['n_independently_double_coded']=n_all
    result['disagreements_before_adjudication']=discordant
    result['pre_adjudication_observed_agreement']=round(1-discordant/n_all,6) if n_all else None
    result['n_missing_comparisons_excluded_from_kappa']=na_count
    result['all_labels_complete']=bool(fully)
    result['status']='human_review_complete' if fully else 'human_review_pending'
    result['pooled_kappa']='not computed: different scales and category structures'
    return result


def apply_consensus(feature_fields,feature_rows,indexed):
    ids=[r['id'] for r in feature_rows]
    if len(set(ids))!=len(ids):raise ValueError('Duplicate ids in feature data')
    if not set(JUDGMENT_FIELDS).issubset(feature_fields):
        raise ValueError('Feature matrix must include all 54 HITL judgment columns')
    if set(indexed)!={(rid,n) for rid in ids for n in JUDGMENT_FIELDS}:
        raise ValueError('Human review grid does not match dataset identifiers or feature names')
    for key,r in indexed.items():
        if not all(r.get(c,'').strip() for c in ('reviewer_a','reviewer_b','consensus')):
            raise ValueError('Unreviewed field: '+str(key))
        for c in ('reviewer_a','reviewer_b','consensus'):canonical(key[1],r[c].strip())
    output=[]
    for r in feature_rows:
        x=dict(r)
        for name in JUDGMENT_FIELDS:
            raw=canonical(name,indexed[(r['id'],name)]['consensus'])
            if raw=='NA':x[name]=None
            elif name in COUNT or name.startswith('sem_') and name[4:-6] in (DIMENSIONS+BINARY):x[name]=int(raw)
            else:x[name]=raw
        output.append(x)
    return output


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('feature_csv');p.add_argument('ratings_csv')
    p.add_argument('--report',required=True)
    p.add_argument('--validated-output',help='Requires complete independent and adjudicated ratings for all 54 fields x emails')
    args=p.parse_args(argv)
    feature_fields,features=read_table(args.feature_csv)
    if 'id' not in feature_fields:raise ValueError('Missing email id')
    indexed=load_review(args.ratings_csv,[r['id'] for r in features])
    report=calculate_report(indexed)
    target=Path(args.report);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if args.validated_output:
        reviewed=apply_consensus(feature_fields,features,indexed)
        path=Path(args.validated_output);path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=feature_fields,delimiter=';')
            writer.writeheader();writer.writerows(reviewed)
    print(json.dumps({'status':report['status'],
        'n_double_rated':report['n_independently_double_coded'],
        'disagreements':report['disagreements_before_adjudication']},indent=2))

if __name__=='__main__':main()
