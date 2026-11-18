"""27 HITL content/presentation cues, processed by the shared review protocol."""
from feature_spec import FAMILIES
from coded_runtime import labels
FIELDS=FAMILIES['Annotated message cues']

def compute(rows,cfg):
    return [{name:record[name] for name in FIELDS} for record in labels(rows,cfg)]

if __name__=='__main__':
    from standalone import main
    main('features.annotated_cues')
