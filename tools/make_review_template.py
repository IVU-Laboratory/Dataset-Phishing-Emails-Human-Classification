#!/usr/bin/env python3
"""Create a 54 x N blank human-rating form with traceable candidate proposals.

No reviewer or consensus values are auto-filled. Optional model vote records must match
source SHA256 to guard against attaching LLM labels to different messages.
"""
from pathlib import Path
from argparse import Namespace
import csv,argparse,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.validate_participant_join import read_table
from tools.human_annotation_review import JUDGMENT_FIELDS,CODED_NAMES,SEMANTIC,REVIEW_FIELDS
from coded_engine import recorded_votes,aggregate
from semantic_engine import recorded_votes as recorded_semantic_votes, aggregate_semantic_labels
from core import Config,read_csv
from input_sources import resolve_explicit_sources

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('feature_csv');p.add_argument('output_csv')
    p.add_argument('--coded-votes-file',help='Optional verified model-vote JSON for categorical and content cues')
    p.add_argument('--semantic-votes-file',default=str(ROOT/'assets/semantic_votes.json'),help='Verified model-vote JSON for contextual semantic fields; omit by passing an empty string')
    p.add_argument('--input-csv',default=str(ROOT/'data/emails.csv'))
    p.add_argument('--html-zip',default=str(ROOT/'data/emails.zip'))
    p.add_argument('--html-map',default=str(ROOT/'assets/html_mapping.csv'))
    p.add_argument('--overwrite',action='store_true')
    a=p.parse_args(argv)
    fields,data=read_table(a.feature_csv)
    if not set(JUDGMENT_FIELDS).issubset(fields) or 'id' not in fields:
        raise ValueError('Feature CSV does not contain all 54 judgment fields')
    ids=[r['id'] for r in data]
    if len(ids)!=len(set(ids)):raise ValueError('Feature IDs are not unique')
    models={}
    semantics={}
    if a.coded_votes_file or a.semantic_votes_file:
        rows,_,_=read_csv(a.input_csv)
        if set(r['id'] for r in rows)!=set(ids):raise ValueError('Source ID set mismatch')
        cfg=Config(source='zip',html_zip=a.html_zip,html_map=a.html_map,source_mapping_min_similarity=.80)
        resolve_explicit_sources(rows,cfg)
        if a.coded_votes_file:
            cfg.coded_votes_file=a.coded_votes_file
            votes=recorded_votes(rows,cfg)
            models={r['id']:v for r,v in zip(rows,aggregate(rows,votes),strict=True)}
        if a.semantic_votes_file:
            votes=recorded_semantic_votes(rows,Namespace(votes_file=a.semantic_votes_file,votes=3))
            semantics={r['id']:v for r,v in zip(rows,aggregate_semantic_labels(rows,votes),strict=True)}
    out=Path(a.output_csv);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w' if a.overwrite else 'x',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=REVIEW_FIELDS,delimiter=';')
        writer.writeheader()
        for row in data:
            for feat in JUDGMENT_FIELDS:
                is_coded=feat in CODED_NAMES
                writer.writerow({'id':row['id'],'feature':feat,
                  'existing_value':'',  # Do not expose reference baseline as a reviewer anchor.
                  'llm_proposal':models.get(row['id'],{}).get(feat,'') if is_coded else semantics.get(row['id'],{}).get(feat,''),
                  'reviewer_a':'','reviewer_b':'','consensus':'','evidence_note':''})
    print(f'Created {len(ids)*len(JUDGMENT_FIELDS)} intentionally UNREVIEWED slots; {len(ids)} messages x {len(JUDGMENT_FIELDS)} judgments')

if __name__=='__main__':main()
