#!/usr/bin/env python3
"""Validate actual reviewer transcription for 36 emails x 23 semantic features.

By default, invalid/missing ratings or undocumented third-value
adjudications BLOCK statistical and release exports. Reviewers' social independence
is not inferable from this workbook and must be documented separately.

Usage:
 python validate_and_analyze_semantic23.py INPUT.xlsx --output-dir OUTPUT
"""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import load_workbook
from sklearn.metrics import cohen_kappa_score
import numpy as np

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
EXPECTED = {(str(i), feat) for i in range(1, 37) for feat in FEATURES}
DOMAIN = {x: set(map(str, range(5))) for x in ORDINAL}
DOMAIN.update({x: {'0', '1'} for x in BINARY})
DOMAIN[SENTIMENT] = {'neg', 'neu', 'pos'}
LABELS = ('email_id', 'feature', 'existing_value', 'llm_proposal', 'admitted_domain',
          'reviewer_a', 'reviewer_b', 'consensus')


def s(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def read_rows(wb, sheet):
    ws = wb[sheet]
    ws.reset_dimensions() if wb.read_only else None
    rows = iter(ws.values)
    heads = [s(x) for x in next(rows)]
    return heads, [(r, dict(zip(heads, row))) for r, row in enumerate(rows, start=2)]


def atomic_csv(path, records, fields):
    with open(path, 'w', encoding='utf-8-sig', newline='') as fp:
        out = csv.DictWriter(fp, fieldnames=fields)
        out.writeheader()
        out.writerows(records)


def analyze(input_path, output_dir):
    p = Path(input_path)
    output_dir = Path(output_dir)
    if output_dir.resolve() == p.resolve().parent:  # avoid overwriting input accidentally
        raise ValueError('Output directory must be separate from input workbook directory')
    output_dir.mkdir(parents=True, exist_ok=True)
    issues = []
    def add(level, code, row, email, feature, col, value, detail):
        issues.append(dict(severity=level, code=code, excel_row=row, email_id=email,
                           feature=feature, column=col, entered_value=value, explanation=detail))
    wb = load_workbook(p, data_only=False, read_only=True)
    if 'Semantic_23' not in wb.sheetnames or 'Documented_LLM_Votes' not in wb.sheetnames:
        raise ValueError('Both Semantic_23 and Documented_LLM_Votes sheets are required.')
    h, main = read_rows(wb, 'Semantic_23')
    if not set(LABELS).issubset(h):
        raise ValueError('Missing Semantic_23 columns: ' + repr(set(LABELS) - set(h)))
    vh, votes = read_rows(wb, 'Documented_LLM_Votes')
    vote_req = {'email_id','feature','reading_1','reading_2','reading_3','majority_proposal'}
    if not vote_req.issubset(vh):
        raise ValueError('Missing LLM-vote columns ' + repr(vote_req-set(vh)))
    if len(main) != 828:
        add('BLOCKER', 'ROW_COUNT', 0, '', '', '', len(main), 'Expected exactly 828 semantic rows')
    if len(votes) != len(main):
        add('BLOCKER', 'VOTES_ROW_COUNT', 0,'','','',len(votes),'Votes and review row counts differ')
    seen = set()
    checked = []
    disagreements = 0
    human_match_llm = dict(reviewer_a=0,reviewer_b=0,consensus=0)
    for i, record in main:
        q = {k:s(v) for k,v in record.items()}
        eid, feature = q['email_id'],q['feature']
        key=(eid,feature)
        if key in seen: add('BLOCKER','DUPLICATE',i,eid,feature,'email_id + feature',str(key),'Duplicate key')
        seen.add(key)
        if key not in EXPECTED:
            add('BLOCKER','UNEXPECTED_KEY',i,eid,feature,'email_id + feature',str(key),'Not an expected email-feature slot')
        if feature in DOMAIN:
            for col in ('reviewer_a','reviewer_b','consensus'):
                v=q[col]
                if not v:
                    add('BLOCKER','MISSING_RATING',i,eid,feature,col,v,'Required original human rating or adjudicated consensus is missing')
                elif v not in DOMAIN[feature] and v!='NA':
                    add('BLOCKER','OUT_OF_DOMAIN',i,eid,feature,col,v,'Permitted: '+', '.join(sorted(DOMAIN[feature],key=str)))
                elif v == 'NA':
                    add('BLOCKER','UNEXPLAINED_NA',i,eid,feature,col,v,'NA ratings require separate source documentation')
            if q['llm_proposal'] not in DOMAIN[feature]:
                add('BLOCKER','LLM_INVALID',i,eid,feature,'llm_proposal',q['llm_proposal'],'Archived proposal must be a valid label')
            if q['existing_value'] not in DOMAIN[feature]:
                add('BLOCKER','BASELINE_INVALID',i,eid,feature,'existing_value',q['existing_value'],'Baseline value must be a valid label')
        if q['reviewer_a'] != q['reviewer_b']:
            disagreements += 1
        # A third-value consensus is exceptional even when A and B agree.
        if (q['reviewer_a'] and q['reviewer_b'] and q['consensus']
                and q['consensus'] not in (q['reviewer_a'], q['reviewer_b'])
                ):
            add('BLOCKER','THIRD_VALUE_NO_EVIDENCE',i,eid,feature,'consensus',q['consensus'],
                'Consensus differs from both ratings; validate against original records and document separately')
        for col in human_match_llm:
            if q[col] and q[col]==q['llm_proposal']:
                human_match_llm[col] += 1
        checked.append(q)
    missing = EXPECTED-seen
    if missing:
        for key in sorted(missing):
            add('BLOCKER','MISSING_KEY',0,key[0],key[1],'email_id + feature','', 'Expected row missing')
    for pos, (i,record) in enumerate(votes):
        v={k:s(z) for k,z in record.items()}
        if pos>=len(checked): break
        q=checked[pos]
        if (v['email_id'],v['feature']) != (q['email_id'],q['feature']):
            add('BLOCKER','LLM_ROW_MISALIGN',i,v['email_id'],v['feature'],'row order','',
                f"Expected {q['email_id']}/{q['feature']}")
        counts=Counter(v[f'reading_{j}'] for j in (1,2,3))
        winners=[x for x,n in counts.items() if n>=2]
        proposal=winners[0] if winners else ''
        if v['majority_proposal']!=proposal or q['llm_proposal']!=proposal:
            add('BLOCKER','LLM_VOTE_MISMATCH',i,v['email_id'],v['feature'],
                'llm_proposal',q['llm_proposal'],'Archived 3 votes and two majority proposals differ')
    critical = sum(x['severity']=='BLOCKER' for x in issues)
    output_report = {
        'review_status': 'BLOCKED_PENDING_CORRECTION' if critical else 'DOMAIN_AND_GRID_QC_PASSED_PROVENANCE_UNVERIFIED',
        'social_independence_requires_original_source_confirmation':True,
        'input_file': p.name,
        'sha256_input': hashlib.sha256(p.read_bytes()).hexdigest(),
        'expected_email_count': 36, 'expected_semantic_features': 23,
        'review_rows':len(checked), 'unique_email_feature_keys':len(seen),
        'disagreements_before_adjudication':disagreements,
        'matches_documented_llm':human_match_llm,
        'n_blockers':critical, 'n_warnings':sum(x['severity']=='WARNING' for x in issues),
        'disagreements_lacking_item_level_rationale':disagreements,
        'adjudication_rationale_notes_available':False,
        'issues': issues,
        'scope': 'Only 23 sem_* columns (not the 27 cue fields or 4 design-time descriptors)',
        'independent_coding_provenance': 'Requires original A/B evidence confirmed by the research team',
    }
    (output_dir/'QC_REPORT.json').write_text(json.dumps(output_report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    atomic_csv(output_dir/'QC_ISSUES.csv',issues,
               ['severity','code','excel_row','email_id','feature','column','entered_value','explanation'])
    if critical:
        print(f'BLOCKED: {critical} blockers, {output_report["n_warnings"]} warnings. See {output_dir}/QC_ISSUES.csv')
        return 2

    # Clean output ONLY after every blocker is resolved. Raw reviewer values are preserved.
    per = []
    for f in FEATURES:
        subset=[r for r in checked if r['feature']==f]
        comparable=[r for r in subset if r['reviewer_a']!='NA' and r['reviewer_b']!='NA']
        pairs=[(r['reviewer_a'],r['reviewer_b']) for r in comparable]
        a=[x for x,_ in pairs];b=[y for _,y in pairs]
        agrees=sum(x==y for x,y in pairs)
        if not a:
            kappa = None
        else:
            if f in ORDINAL:
                kappa_raw = cohen_kappa_score([int(x) for x in a],
                                              [int(x) for x in b],
                                              labels=[0,1,2,3,4],weights='quadratic')
            else:
                label_order=sorted(DOMAIN[f])
                kappa_raw = cohen_kappa_score(a,b,labels=label_order)
            kappa = None if not math.isfinite(kappa_raw) else float(kappa_raw)
        per.append(dict(feature=f,weighting='quadratic' if f in ORDINAL else 'unweighted',
                        n_double_rated=len(subset),n_comparable=len(pairs),
                        n_excluded_na=len(subset)-len(pairs),
                        exact_agreement=round(agrees/len(pairs),8) if pairs else None,
                        disagreements=sum(x!=y for x,y in pairs),
                        cohens_kappa=round(kappa,8) if kappa is not None else None,
                        status='ESTIMABLE' if kappa is not None else 'UNDEFINED'))
    kappas=[x['cohens_kappa'] for x in per if x['cohens_kappa'] is not None]
    all_pairs=[r for r in checked if r['reviewer_a']!='NA' and r['reviewer_b']!='NA']
    summary={
        **{k:v for k,v in output_report.items() if k!='issues'},
        'status':'ANALYTICAL_OUTPUT_READY_SUBJECT_TO_PROVENANCE',
        'n_estimable_features':len(kappas),
        'median_feature_cohens_kappa':float(np.median(kappas)) if kappas else None,
        'q1_feature_cohens_kappa':float(np.quantile(kappas,0.25)) if kappas else None,
        'q3_feature_cohens_kappa':float(np.quantile(kappas,0.75)) if kappas else None,
        'exact_agreement_comparable_pairs':sum(r['reviewer_a']==r['reviewer_b'] for r in all_pairs)/len(all_pairs) if all_pairs else None,
        'n_comparable_pairs':len(all_pairs),'n_na_excluded':len(checked)-len(all_pairs),
        'individual_adjudication_rationales_retained':False,
        'per_feature':per,
    }
    atomic_csv(output_dir/'human_ratings_semantic23.csv',
               [{k:r[k] for k in ('email_id','feature','existing_value','llm_proposal',
                  'reviewer_a','reviewer_b','consensus')} for r in checked],
               ['email_id','feature','existing_value','llm_proposal','reviewer_a',
                'reviewer_b','consensus'])
    atomic_csv(output_dir/'Supplementary_Table_S1_23.csv',per,
               list(per[0]))
    atomic_csv(output_dir/'Semantic23_Consensus_Changes.csv',[
        dict(email_id=r['email_id'],feature=r['feature'],baseline=r['existing_value'],
             consensus=r['consensus'],reviewer_a=r['reviewer_a'],reviewer_b=r['reviewer_b'])
        for r in checked if r['consensus'] != r['existing_value']],
        ['email_id','feature','baseline','consensus','reviewer_a','reviewer_b'])
    by_id=defaultdict(dict)
    for r in checked:
        by_id[r['email_id']][r['feature']] = '' if r['consensus']=='NA' else r['consensus']
    atomic_csv(output_dir/'Semantic23_Consensus_By_Email.csv',
               [dict(email_id=str(i),**by_id[str(i)]) for i in range(1,37)],
               ['email_id']+FEATURES)
    (output_dir/'HUMAN_AGREEMENT_23.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    (output_dir/'PAPER_RESULTS_AFTER_PROVENANCE_CHECK.txt').write_text(
        'DO NOT CITE WITHOUT RESEARCH-TEAM CONFIRMATION OF INDEPENDENT ORIGINAL RATINGS\n'
        f"Median per-feature Cohen kappa: {summary['median_feature_cohens_kappa']:.4f}\n"
        f"IQR: {summary['q1_feature_cohens_kappa']:.4f} to {summary['q3_feature_cohens_kappa']:.4f}\n"
        f"Observed exact agreement: {summary['exact_agreement_comparable_pairs']:.2%}\n"
        f"Estimable descriptors: {len(kappas)} of 23\n"
        f"Excluded NA pairs: {summary['n_na_excluded']}\n",encoding='utf-8')
    print(f"QC passed for 828 semantic rows; outputs in {output_dir}; original independent ratings remain subject to provenance confirmation.")
    return 0


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook',help='Original English annotation workbook')
    parser.add_argument('--output-dir',required=True,help='New dedicated directory (private)')
    args=parser.parse_args()
    raise SystemExit(analyze(args.workbook,args.output_dir))
