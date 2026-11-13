"""Twelve ordinal (0..4) contextual content dimensions for each email."""
from feature_spec import FAMILIES
from semantic_runtime import labels
FIELDS=FAMILIES['Contextual semantic dimensions']

def compute(rows,cfg):
    return [{name:record[name] for name in FIELDS} for record in labels(rows,cfg)]

if __name__=='__main__':
    from standalone import main
    main('features.semantic_dimensions')
