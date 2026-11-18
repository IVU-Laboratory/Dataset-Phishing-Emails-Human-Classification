"""Study metadata plus four coded descriptors routed via the unified annotation workflow."""
from feature_spec import FAMILIES
from coded_runtime import labels
FIELDS=FAMILIES['Email context and experimental labels']
CODED={'topic','difficulty_level','emotional_trigger','persuasion_principle'}

def compute(rows,cfg):
    judged=labels(rows,cfg)
    result=[]
    for row,annotation in zip(rows,judged,strict=True):
        values={}
        for key in FIELDS:
            if key in CODED:
                values[key]=annotation[key]
                continue
            raw=row.get(key)
            if raw in (None,'','NULL','null','NaN'):values[key]=None
            elif key in ('phishing','counterpart','counterpart_email_id'):
                try:values[key]=int(raw)
                except (ValueError,TypeError):values[key]=raw
            else:values[key]=raw
        result.append(values)
    return result

if __name__=='__main__':
    from standalone import main
    main('features.context')
