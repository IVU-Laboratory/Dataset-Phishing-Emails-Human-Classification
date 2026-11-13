"""Linguistic and personal-reference descriptors; exact upstream computation, curated columns only."""
from extract_textual import compute as calculate
from curated_utils import subset
from feature_spec import GROUPS
NAMES=GROUPS['Linguistic and personal-reference features']
def compute(rows,cfg):return subset(calculate(rows,cfg),NAMES)

if __name__=="__main__":
    from standalone import main
    main(compute)
