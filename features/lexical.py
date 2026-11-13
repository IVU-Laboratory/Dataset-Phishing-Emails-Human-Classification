"""Counts of English thematic phrases; lexical occurrence is not semantic validation."""
import json
from core import ROOT,all_text,count_phrases
from feature_spec import FAMILIES
LEXICONS=json.loads((ROOT/'assets/lexicons.json').read_text('utf-8'))['LEXICONS']
FIELDS=FAMILIES['Thematic lexical signals']
def compute(rows,cfg):
    return [{name:count_phrases(all_text(row),LEXICONS[name[4:-6]])
              for name in FIELDS} for row in rows]

if __name__=='__main__':
    from standalone import main
    main('features.lexical')
