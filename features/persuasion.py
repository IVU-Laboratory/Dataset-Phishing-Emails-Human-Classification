"""Six binary persuasion-technique cues: multiple cues may coexist in one email."""
from feature_spec import FAMILIES
from semantic_runtime import labels
FIELDS=FAMILIES['Persuasion cues']

def compute(rows,cfg):
    return [{name:record[name] for name in FIELDS} for record in labels(rows,cfg)]

if __name__=='__main__':
    from standalone import main
    main('features.persuasion')
