"""Static URL descriptors; no outgoing HTTP request, DNS lookup, TLS or URL redirection."""
from extract_url import compute as calculate
from curated_utils import subset
from feature_spec import GROUPS
NAMES=GROUPS['Static URL structure and lexical features']+[n for n in GROUPS['Email HTML and interaction affordances'] if n.startswith('url_display_')]
def compute(rows,cfg):return subset(calculate(rows,cfg),NAMES)

if __name__=="__main__":
    from standalone import main
    main(compute)
