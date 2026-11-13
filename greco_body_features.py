"""Four offline Greco-family body measures retained as distinct and precisely defined."""
import re
from core import markup,clean_text,flat_text,words,count_phrases
from feature_spec import GROUPS
NAMES=['body_no_vowel_ratio','special_chars_body','body_account_count','body_bank_count']
SPECIAL=set('.,!?@\\:\u00a3$\u20ac/-;*%+_')
def compute(rows,cfg):
    out=[]
    for row in rows:
        text=clean_text(markup(row));w=words(text)
        out.append({
            'body_no_vowel_ratio':sum(not re.search(r'[aeiouy]',token,re.I) for token in w)/len(w) if w else None,
            'special_chars_body':sum(char in SPECIAL or ord(char)>127 for char in flat_text(text)),
            'body_account_count':count_phrases(text,['account']),
            'body_bank_count':count_phrases(text,['bank']),
        })
    return out

if __name__=="__main__":
    from standalone import main
    main(compute)
