"""Contextual semantic annotations: hash-checked replay, fresh OpenAI API, or unavailable.

Recorded mode reuses previously produced ratings, NOT independent blind raters.
Static mode intentionally does not relabel dictionary heuristics as semantic human-like judgments;
the 23 contextual columns remain blank. Offline lexical feature families still work.
"""
from argparse import Namespace
from feature_spec import GROUPS
from semantic_feature_extractor import recorded_votes,openai_votes,make_semantic_rows
CATEGORIES=['Contextual semantic dimensions (exploratory AI ratings)',
            'Persuasion cues (exploratory AI ratings)',
            'Emotional cues and tone (exploratory AI ratings)']
NAMES=[name for g in CATEGORIES for name in GROUPS[g]]
def compute(rows,cfg):
    if cfg.semantic_method in ('static','none'):
        return [{k:None for k in NAMES} for _ in rows]
    args=Namespace(votes_file=cfg.votes_file,votes=3,model=cfg.model,timeout=cfg.timeout,
                   retries=cfg.retries,max_characters=cfg.max_characters)
    if cfg.semantic_method=='recorded':
        triplets=recorded_votes(rows,args)
        method='recorded_three_readings_single_assistant'
    elif cfg.semantic_method=='openai':
        triplets=openai_votes(rows,args)
        method='openai_api_three_separate_requests'
    else:raise ValueError('Unrecognized semantic method')
    enriched,_=make_semantic_rows(rows,triplets,method=method,model=cfg.model if method.startswith('openai') else 'ChatGPT same assistant 3 readings')
    return [{name:row[name] for name in NAMES} for row in enriched]

if __name__=="__main__":
    from standalone import main
    main(compute)
