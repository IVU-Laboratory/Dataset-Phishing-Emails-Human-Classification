"""Original dominant annotations and rule-based multilabels are separate."""
from core import all_text,count_phrases,slug,run_module
from extract_lexical import ASSETS
from schema import feature
PERSUASION=ASSETS['PERSUASION'];EMOTIONS=ASSETS['EMOTIONS']
for prefix,dictionary in [('pp',PERSUASION),('et',EMOTIONS)]:
    for k in dictionary:
        for suffix in ['', '_cues']:
            feature(prefix+'_'+k+suffix,'psychology_proxy',k.replace('_',' ')+' ('+('occorrenze' if suffix else 'indizio presente')+')','Longest nonoverlapping phrase matches in assets/lexicons.json'+('' if suffix else '; int(count>0)'),dtype='int',scope='subject_body',status='proxy',limitation='Lexical cues only, not reliable detection of psychological principles or emotions. Zero means no lexicon hit, NOT confirmed absence.')
for n,f in [('pp_count','Sum of six pp_* indicators'),('et_count','Sum of four et_* indicators'),('total_cue_count','pp_count + et_count')]:
    feature(n,'psychology_proxy',n.replace('_',' '),f,dtype='int',scope='subject_body',status='derived',limitation='Number of detected categories, NOT number of phrase occurrences.')
for n,m in [('main_persuasion','Principio dominante originale'),('main_emotion','Emozione dominante originale'),('persuasion_emotion_configuration','Configurazione originale principio/emozione')]:
    feature(n,'original_label_derived',m,'Normalized original CSV persuasion_principle/emotional_trigger; never inferred from lexical rule predictions',dtype='string',unit='label',scope='original annotations',status='derived',limitation='Not an independent predictor of the same original labels. Single-label originals cannot establish true absence of other categories.')
for n,m in [('main_persuasion_auto','Principio dominante secondo regole'),('main_emotion_auto','Emozione dominante secondo regole'),('persuasion_emotion_configuration_auto','Configurazione stimata con regole')]:
    feature(n,'psychology_proxy',m,'Largest cue count; not_detected for zero; tie for multiple maxima. No arbitrary first-category tie break.',dtype='string',unit='label',scope='subject_body',status='proxy')
for n in ['main_persuasion_auto_tied_labels','main_emotion_auto_tied_labels']:
    feature(n,'psychology_proxy','Categorie a pari merito','Sorted labels separated by | when main label is tie; otherwise empty',dtype='string',unit='label',status='diagnostic')

def dominant(counts):
    top=max(counts.values(),default=0)
    if not top:return 'not_detected',''
    labels=sorted(k for k,v in counts.items() if v==top)
    return (labels[0],'') if len(labels)==1 else ('tie','|'.join(labels))
def original_label(value):
    name=slug(value or '')
    return {'commitment_and_consistency':'commitment_consistency'}.get(name,name) or 'not_annotated'

def compute(rows,args):
    out=[]
    for row in rows:
        text=all_text(row);pc={k:count_phrases(text,p) for k,p in PERSUASION.items()};ec={k:count_phrases(text,p) for k,p in EMOTIONS.items()}
        d={}
        for prefix,counts in [('pp',pc),('et',ec)]:
            for k,v in counts.items():d[prefix+'_'+k]=int(v>0);d[prefix+'_'+k+'_cues']=v
        d['pp_count']=sum(v>0 for v in pc.values());d['et_count']=sum(v>0 for v in ec.values());d['total_cue_count']=d['pp_count']+d['et_count']
        origp=original_label(row.get('persuasion_principle'));orige=original_label(row.get('emotional_trigger'))
        mp,tp=dominant(pc);me,te=dominant(ec)
        d.update(main_persuasion=origp,main_emotion=orige,persuasion_emotion_configuration=origp+'|'+orige,main_persuasion_auto=mp,main_emotion_auto=me,persuasion_emotion_configuration_auto=mp+'|'+me,main_persuasion_auto_tied_labels=tp,main_emotion_auto_tied_labels=te)
        out.append(d)
    return out
if __name__=='__main__':run_module(compute,'Original dominant annotations and multilabel lexical cues, v2')
