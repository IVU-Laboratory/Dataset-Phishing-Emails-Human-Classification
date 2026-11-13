"""Unknown dictionary tokens are cues, not confirmed spelling errors."""
from textblob import en
from core import clean_text,markup,words,EMAIL_RE,URL_RE,run_module
from extract_readability import dictionary
from schema import feature
# Fixed exclusions, not derived from class labels or original human annotations.
BRANDS={'paypal','linkedin','instagram','netflix','amazon','ryanair','vinted','zalando','revolut','etsy','shein','temu','microsoft','vodafone','ebay','dhl','gls','nordvpn','nord','google','facebook','nike','booking','warner','bros','zara'}
for n,m in [('spelling_unknown_unique_count','Tipi lessicali non riconosciuti'),('spelling_unknown_token_count','Occorrenze lessicali non riconosciute'),('spelling_checked_token_count','Token sottoposti al controllo')]:
    feature(n,'spelling',m,'English CMU or TextBlob dictionary membership; >=3-letter non-allcaps tokens; excludes URLs/email addresses and frozen brand list',dtype='int',status='proxy',limitation='Unknown names/jargon are not necessarily spelling errors; no grammar checking.')
feature('no_misspelled_words','spelling','Alias storico: numero di token distinti sconosciuti','Alias spelling_unknown_unique_count; NOT human spelling_errors_count',alias_of='spelling_unknown_unique_count',status='alias')
def compute(rows,args):
    out=[]
    for row in rows:
        text=URL_RE.sub(' ',EMAIL_RE.sub(' ',clean_text(markup(row))))
        terms=[x.casefold().replace('\u2019',"'") for x in words(text) if len(x)>=3 and not x.isupper() and x.casefold() not in BRANDS]
        unknown=[w for w in terms if not (w in dictionary() or en.spelling.get(w,0)>0)]
        out.append({'spelling_unknown_unique_count':len(set(unknown)),'spelling_unknown_token_count':len(unknown),'spelling_checked_token_count':len(terms),'no_misspelled_words':len(set(unknown))})
    return out
if __name__=='__main__':run_module(compute,'Dictionary-membership spelling cues, v2')
