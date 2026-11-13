"""English readability metrics and dictionary-unknown token counts."""
from extract_readability import compute as measure
from extract_spelling import compute as spelling
from curated_utils import subset
from feature_spec import GROUPS
NAMES=['flesch_reading_ease','flesch_kincaid_grade','automated_readability_index','spelling_unknown_token_count']
def compute(rows,cfg):
    a=measure(rows,cfg);b=spelling(rows,cfg)
    return subset([{**x,**y} for x,y in zip(a,b,strict=True)],NAMES)

if __name__=="__main__":
    from standalone import main
    main(compute)
