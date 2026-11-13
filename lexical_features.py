"""Frozen English-lexicon nonoverlapping phrase counts; not a psychometric instrument."""
from extract_lexical import compute as calculate
from curated_utils import subset
from feature_spec import GROUPS
NAMES=GROUPS['English thematic lexical counts']
def compute(rows,cfg):return subset(calculate(rows,cfg),NAMES)

if __name__=="__main__":
    from standalone import main
    main(compute)
