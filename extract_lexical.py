"""Frozen, editable English lexicons; not a validated psychological instrument."""
import json
from core import ROOT,all_text,count_phrases,run_module
from schema import feature
ASSETS=json.loads((ROOT/'assets/lexicons.json').read_text('utf-8'))
LEXICONS=ASSETS['LEXICONS']
NAMES={'urgency':'Urgenza/scadenze','threat_loss':'Minacce e perdite','gain_reward':'Premi e ricompense','promotion':'Promozioni','workflow':'Procedure lavorative','internal':'Comunicazione interna','employment':'Rapporto di lavoro','security':'Sicurezza e account','financial':'Pagamenti e denaro','action':'Richieste di azione'}
for k in LEXICONS:
    feature('lex_'+k+'_count','lexical',NAMES[k]+': occorrenze','Longest nonoverlapping whole-phrase matches within this lexicon; subject + visible body',dtype='int',scope='subject_body',limitation='Different lexicons may overlap. Frozen English lexicons in assets/lexicons.json; no negation/context interpretation.')
    feature('lex_'+k+'_present','lexical',NAMES[k]+': presenza','int(lex_'+k+'_count > 0)',dtype='int',scope='subject_body',status='derived')
def compute(rows,args):
    out=[]
    for r in rows:
        text=all_text(r);d={}
        for k,lex in LEXICONS.items():
            n=count_phrases(text,lex);d['lex_'+k+'_count']=n;d['lex_'+k+'_present']=int(n>0)
        out.append(d)
    return out
if __name__=='__main__':run_module(compute,'Lexical counts, v2')
