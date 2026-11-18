#!/usr/bin/env python3
"""Build a verified HITL export only from both model archives and a completed A/B review.

This command checks file evidence, not the social fact of reviewer independence.
Input review.csv must have been produced and completed using make_review_template.py.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from argparse import Namespace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from core import Config,read_csv
from input_sources import resolve_explicit_sources
from coded_engine import recorded_votes as coded_recorded,aggregate as coded_majority
from semantic_engine import recorded_votes as sem_recorded,aggregate_semantic_labels
from tools.human_annotation_review import load_review,calculate_report,canonical,JUDGMENT_FIELDS
from run_pipeline import main as run

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def verify_proposals(rows,review,coded_file,semantic_file):
    cfg=Config(source='zip',html_zip=str(ROOT/'data/emails.zip'),
        html_map=str(ROOT/'assets/html_mapping.csv'),source_mapping_min_similarity=.80)
    resolve_explicit_sources(rows,cfg)
    cfg.coded_votes_file=str(coded_file)
    a=coded_recorded(rows,cfg)
    b=sem_recorded(rows,Namespace(votes_file=str(semantic_file),votes=3))
    left=coded_majority(rows,a)
    right=aggregate_semantic_labels(rows,b)
    for row,c,s in zip(rows,left,right,strict=True):
        for feature,value in {**c,**s}.items():
            slot=review[(row['id'],feature)]
            proposal=slot.get('llm_proposal','').strip()
            expected='' if value is None else canonical(feature,value)
            got='' if not proposal else canonical(feature,proposal)
            if got!=expected:
                raise ValueError(f'Model proposal mismatch for {row["id"]}/{feature}: review={got!r}, recorded={expected!r}')
    return a,b

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--coded-votes-file',required=True)
    p.add_argument('--semantic-votes-file',required=True)
    p.add_argument('--human-ratings',required=True)
    p.add_argument('--output-dir',required=True)
    args=p.parse_args(argv)
    out=Path(args.output_dir)
    if out.exists() and any(out.iterdir()):p.error('Output directory must be new/empty to protect immutable releases')
    src=ROOT/'data/emails.csv'
    rows,_,_=read_csv(src)
    review=load_review(args.human_ratings,[r['id'] for r in rows])
    stats=calculate_report(review)
    if stats['status']!='human_review_complete':raise ValueError('The complete independent-human review is required')
    verify_proposals(rows,review,args.coded_votes_file,args.semantic_votes_file)
    out.mkdir(parents=True,exist_ok=True)
    csvfile=out/'EmailFeatures_HITL.csv';xlsx=out/'EmailFeatures_HITL.xlsx'
    review_json=out/'human_agreement.json';run_json=out/'run_manifest.json'
    run([str(src),str(xlsx),'--source','zip','--html-zip',str(ROOT/'data/emails.zip'),
         '--html-map',str(ROOT/'assets/html_mapping.csv'),
         '--coded-method','recorded','--coded-votes-file',str(args.coded_votes_file),
         '--semantic-method','recorded','--votes-file',str(args.semantic_votes_file),
         '--human-ratings',str(args.human_ratings),'--review-report',str(review_json),
         '--csv-output',str(csvfile),'--manifest',str(run_json)])
    report={'release_status':'HITL_consensus_exported_from_supplied_evidence',
         'email_count':len(rows),'feature_count':142,'judgment_feature_count':54,
         'independent_review_slots':len(rows)*len(JUDGMENT_FIELDS),
         'recorded_model_vote_evidence':'both schema-specific archives checked against email source hashes',
         'social_independence_of_reviewers':'requires research-team verification',
         'sha256':{str(k):digest(v) for k,v in {
           'model_cue_votes':args.coded_votes_file,'model_context_votes':args.semantic_votes_file,
           'reviewer_adjudication':args.human_ratings,'validated_csv':csvfile,
           'validated_xlsx':xlsx,'human_agreement':review_json,'pipeline_run':run_json}.items()}}
    (out/'VALIDATED_ARTIFACT.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Export complete:',out)

if __name__=='__main__':main()
