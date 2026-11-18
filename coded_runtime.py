"""Shared 31-field proposal/baseline cache; human consensus is applied by the review gate."""
from pathlib import Path
import json
from coded_engine import source_annotations,openai_votes,recorded_votes,aggregate
from coded_prompts import CODED_NAMES

def labels(rows,cfg):
    prior=getattr(cfg,'_coded_cache',None)
    if prior is not None:
        source_id,values=prior
        if source_id!=id(rows):raise ValueError('Coding cache reused with another email batch')
        return values
    method=getattr(cfg,'coded_method','source')
    if method=='source':result=source_annotations(rows)
    elif method=='none':result=[{name:None for name in CODED_NAMES} for r in rows]
    elif method in ('openai','recorded'):
        if method=='openai':
            doc=openai_votes(rows,cfg)
            dest=Path(cfg.coded_votes_output)
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('x',encoding='utf-8') as f:json.dump(doc,f,ensure_ascii=False,indent=2)
        else:doc=recorded_votes(rows,cfg)
        result=aggregate(rows,doc)
    else:raise ValueError('Unknown --coded-method: '+method)
    cfg._coded_cache=(id(rows),result)
    return result
