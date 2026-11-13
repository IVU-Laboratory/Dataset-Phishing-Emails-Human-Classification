"""English readability: offline CMU pronunciations + recorded fallback heuristic."""
import re,math
from functools import lru_cache
import cmudict
from core import clean_text,markup,words,sentences,run_module
from schema import feature
SOURCE='https://github.com/textstat/textstat; CMU dictionary: https://github.com/cmusphinx/cmudict'
DEFS={
'flesch_reading_ease':('Leggibilita Flesch per inglese','206.835 - 1.015*(words/sentences) - 84.6*(syllables/words)'),
'flesch_kincaid_grade':('Livello scolastico Flesch-Kincaid inglese','0.39*(words/sentences) + 11.8*(syllables/words) - 15.59'),
'smog':('SMOG su testo con almeno 30 unita-frase','1.043*sqrt(30*polysyllabic_words/sentences) + 3.1291; blank for <30 sentences'),
'smog_extrapolated':('SMOG estrapolato, non validato per testi brevi','Same formula for >=3 units; separate from smog, not validated for <30 sentences'),
'automated_readability_index':('Indice ARI','4.71*(letters+digits)/alphanumeric_whitespace_tokens + .5*tokens/sentences - 21.43'),
'reading_syllable_mean':('Media sillabe per parola','Total estimated syllables / alphabetic word tokens'),
'reading_syllable_count':('Numero stimato di sillabe','CMU first pronunciation, hyphen components split; deterministic fallback for unknown words'),
'reading_polysyllabic_count':('Parole con almeno tre sillabe','Number of word tokens whose estimated syllables >=3'),
'reading_syllable_fallback_ratio':('Quota parole con conteggio sillabe euristico','Words not wholly covered by CMU / alphabetic words'),
'flesch_vacca':('Flesch-Vacca: solo calcolo richiesto, FUORI LINGUA','206 - 0.65*(100*estimated_syllables/words) - words/sentences; whole-text rates; not validated for English'),
'reading_smog_30_sentences':('Soglia di 30 unita-frase raggiunta','int(sentence_count>=30); does NOT guarantee linguistic validity'),
}
for n,(m,f) in DEFS.items():feature(n,'readability',m,f,dtype='int' if n in ['reading_syllable_count','reading_polysyllabic_count','reading_smog_30_sentences'] else 'float',unit='score',status='out_of_language' if n=='flesch_vacca' else 'estimate',scope='visible_body',source='https://doi.org/10.1007/s13187-021-02076-1' if n=='flesch_vacca' else SOURCE,limitation=('Requested arithmetic comparison ONLY; Italian-adapted formula applied to English with English syllable estimates; NOT a validated English score. Whole-text rates normalized to 100 words, not a sampled 100-word passage. ' if n=='flesch_vacca' else '')+'English-only. Punkt segmentation may include final fragments; headings/list boundaries are whitespace, not new sentences. No clipping to artificial score bounds; no automatic language detection.')
@lru_cache(maxsize=1)
def dictionary():return cmudict.dict()

def fallback(w):
    w=re.sub('[^a-z]','',w.casefold())
    if not w:return 1
    n=len(re.findall('[aeiouy]+',w))
    if len(w)>3 and w.endswith('e') and not w.endswith(('le','ye')):n-=1
    if w.endswith(('ed','es')) and not w.endswith(('ted','ded','ses','zes')) and n>1:n-=1
    return max(1,n)
@lru_cache(maxsize=50000)
def syllables(word):
    pieces=word.casefold().replace('\u2019',"'").split('-');n=0;unknown=False
    for p in pieces:
        pronunciations=dictionary().get(p)
        if pronunciations:n+=sum(x[-1:].isdigit() for x in pronunciations[0])
        else:n+=fallback(p);unknown=True
    return max(1,n),unknown

def measures(text):
    w=words(text);s=sentences(text);n=len(w);k=len(s)
    if not n or not k:return {name:(0 if name=='reading_smog_30_sentences' else None) for name in DEFS}
    sy=[syllables(x) for x in w];total=sum(x[0] for x in sy);poly=sum(x[0]>=3 for x in sy);asl=n/k;asw=total/n
    sm=1.043*math.sqrt(30*poly/k)+3.1291
    wt=sum(any(c.isalnum() for c in t) for t in text.split());nc=sum(c.isalnum() for c in text)
    return dict(zip(DEFS,[206.835-1.015*asl-84.6*asw,.39*asl+11.8*asw-15.59,sm if k>=30 else None,sm if k>=3 else None,4.71*nc/wt+.5*wt/k-21.43 if wt else None,asw,total,poly,sum(x[1] for x in sy)/n,206-65*asw-asl,int(k>=30)]))
def compute(rows,args):return [measures(clean_text(markup(r))) for r in rows]
if __name__=='__main__':run_module(compute,'English readability, v2')
