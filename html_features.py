"""HTML-email DOM and clickable-affordance descriptors (not linked-webpage features)."""
from extract_structural import compute as calculate
from curated_utils import subset
from feature_spec import GROUPS
NAMES=[n for n in GROUPS['Email HTML and interaction affordances'] if not n.startswith('url_display_')]
def compute(rows,cfg):return subset(calculate(rows,cfg),NAMES)

if __name__=="__main__":
    from standalone import main
    main(compute)
