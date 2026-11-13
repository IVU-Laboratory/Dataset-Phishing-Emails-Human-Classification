"""Four message-level emotion cues and a contextual sentiment label."""
from feature_spec import FAMILIES
from semantic_runtime import labels
FIELDS=FAMILIES['Emotional cues and overall tone']

def compute(rows,cfg):
    return [{name:record[name] for name in FIELDS} for record in labels(rows,cfg)]

if __name__=='__main__':
    from standalone import main
    main('features.emotions')
