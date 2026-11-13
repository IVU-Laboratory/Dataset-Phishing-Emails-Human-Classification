"""TextBlob sentiment proxies (-1..1 polarity and 0..1 subjectivity)."""
from extract_sentiment import compute as calculate
from curated_utils import subset
from feature_spec import GROUPS
NAMES=GROUPS['Lexicon-based tone']
def compute(rows,cfg):return subset(calculate(rows,cfg),NAMES)

if __name__=="__main__":
    from standalone import main
    main(compute)
