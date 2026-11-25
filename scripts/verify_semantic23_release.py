#!/usr/bin/env python3
"""Verify final email, participant, and response tables after the DVC build."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

FEATURES = [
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
    'sem_sentiment_final',
]


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    if not fields or len(fields)!=len(set(fields)):
        raise ValueError('Invalid CSV columns in ' + path)
    return fields, rows


def run(args):
    ef, em = read(args.emails)
    uf, us = read(args.users)
    rf, rs = read(args.responses)
    problems=[]
    def require(cond, reason):
        if not cond: problems.append(reason)
    for label, fields, rows, dims in [('emails',ef,em,(143,36)),('users',uf,us,(29,541)),('responses',rf,rs,(176,6479))]:
        require((len(fields),len(rows))==dims,f'{label}: expected {dims[1]} rows x {dims[0]} fields, got {len(rows)} x {len(fields)}')
    emails={r.get('id'):r for r in em}
    require(len(emails)==36,'Email identifiers must be unique')
    require(len({r.get('user_id') for r in us})==541,'Participant identifiers must be unique')
    require(all(f in ef for f in FEATURES),'Email semantic features missing')
    require(all('stimulus_'+f in rf for f in FEATURES),'Prefixed response semantic features missing')
    mismatch=[]
    if not problems:
        for i,r in enumerate(rs,start=2):
            src=emails.get(r.get('email_id'))
            if src is None:
                mismatch.append((i,'email_id',r.get('email_id')))
                continue
            for feat in FEATURES:
                if r['stimulus_'+feat]!=src[feat]:
                    mismatch.append((i,feat,r['stimulus_'+feat]+' != '+src[feat]))
                    if len(mismatch)>=50:break
            if len(mismatch)>=50:break
    require(not mismatch,'Response/email feature mismatch: '+str(mismatch[:5]))
    summary={'status':'PASS' if not problems else 'FAIL','email_rows':len(em),'user_rows':len(us),
             'response_rows':len(rs),'semantic_fields_checked':len(FEATURES),
             'constant_semantic_fields':[f for f in FEATURES if len({r[f] for r in em})==1] if not problems else [],
             'social_proof_positive_emails':sum(r.get('sem_pp_social_proof_final')=='1' for r in em),
             'errors':problems}
    out=Path(args.report);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))
    return 0 if not problems else 2

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--emails',default='data/dist/emails.csv')
    p.add_argument('--users',default='data/dist/users.csv')
    p.add_argument('--responses',default='data/dist/users_responses_to_emails.csv')
    p.add_argument('--report',default='reports/SEMANTIC23_RELEASE_INTEGRITY.json')
    raise SystemExit(run(p.parse_args()))
