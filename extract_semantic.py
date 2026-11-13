"""Three independent exploratory proxies per dimension; no arbitrary averaging."""
from core import all_text,count_phrases,run_module
from extract_lexical import ASSETS,LEXICONS
from vectorizers import models_for
from schema import feature
DESCRIPTIONS=ASSETS['DESCRIPTIONS'];LEX_MAP=ASSETS['LEX_MAP']
MEANINGS={
'organizational_relevance':'Rilevanza rispetto al contesto organizzativo',
'routine_workflow_mimicry':'Imitazione apparente di procedure lavorative',
'personalization':'Personalizzazione apparente',
'contextual_plausibility':'Plausibilita contestuale apparente',
'action_specificity':'Specificita dell\'azione richiesta',
'consequence_severity':'Gravita delle conseguenze prospettate',
'urgency':'Urgenza espressa',
'promotional_style':'Stile promozionale',
'internal_communication_cues':'Indizi di comunicazione interna',
'employment_relevance':'Rilevanza lavorativa',
'security_relevance':'Rilevanza di sicurezza informatica',
'financial_relevance':'Rilevanza economica',
}
for k in DESCRIPTIONS:
    for method in ['lexical','tfidf_word','tfidf_char']:
        formula=('min(1, nonoverlapping lexicon matches / --lexical-saturation)' if method=='lexical' else 'Cosine similarity to fixed English description; TF-IDF fitted on descriptions ONLY, not on test emails')
        feature(k+'_'+method,'semantic_proxy',MEANINGS[k]+' ['+method+']',formula,dtype='float',unit='0..1 proxy',scope='subject_body',status='proxy',limitation='Not validated semantic judgment. In particular plausibility and organizational relevance need external context; scores measure lexical/description affinity only. Three methods are not averaged.')
def compute(rows,args):
    texts=[all_text(r) for r in rows];models,_=models_for(rows,args);desc=list(DESCRIPTIONS.values())
    wm=models['semantic_word'];cm=models['semantic_char']
    w=(wm.transform(texts)@wm.transform(desc).T).toarray();c=(cm.transform(texts)@cm.transform(desc).T).toarray();out=[]
    for i,text in enumerate(texts):
        d={}
        for j,k in enumerate(DESCRIPTIONS):
            lex=set(x for cat in LEX_MAP[k] for x in LEXICONS[cat])
            if k=='personalization':lex={'dear','hello','hi','your account','order number','customer id','your name','reference number'}
            rule=min(1.0,count_phrases(text,lex)/args.lexical_saturation)
            d[k+'_lexical']=rule;d[k+'_tfidf_word']=float(w[i,j]);d[k+'_tfidf_char']=float(c[i,j])
        out.append(d)
    return out
if __name__=='__main__':run_module(compute,'Semantic proxies: 12 dimensions x 3 methods, v2')
