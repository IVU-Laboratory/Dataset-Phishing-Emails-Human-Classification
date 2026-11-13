"""Safe JSON TF-IDF persistence, no pickle, explicit fit/transform separation."""
from __future__ import annotations
import json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer,TfidfTransformer
from core import clean_text,markup,read_csv,sha256
from extract_lexical import ASSETS

class FrozenVector:
    def __init__(self,params,documents=None,state=None):
        params=dict(params)
        if 'ngram_range' in params:params['ngram_range']=tuple(params['ngram_range'])
        self.params=params;self.vector=TfidfVectorizer(**params);self.empty=False
        if state is not None:
            vocab=state['vocabulary'];idf=state['idf']
            if not vocab:self.empty=True;return
            if sorted(vocab.values())!=list(range(len(vocab))) or len(vocab)!=len(idf) or any(not math.isfinite(x) or x<=0 for x in idf):raise ValueError('Invalid TF-IDF JSON state')
            self.vector.vocabulary_=vocab;self.vector.fixed_vocabulary_=True
            self.vector._tfidf=TfidfTransformer(norm=params.get('norm','l2'),sublinear_tf=params.get('sublinear_tf',False))
            self.vector._tfidf.idf_=np.array(idf)
        else:
            try:self.vector.fit(documents or [''])
            except ValueError as e:
                if 'empty vocabulary' not in str(e):raise
                self.empty=True
    def transform(self,texts):return csr_matrix((len(texts),0)) if self.empty else self.vector.transform(texts)
    def state(self):return {'params':self.params,'vocabulary':{} if self.empty else self.vector.vocabulary_,'idf':[] if self.empty else self.vector.idf_.tolist()}

@lru_cache(maxsize=8)
def _fit(reference_texts,state_text):
    descriptions=list(ASSETS['DESCRIPTIONS'].values())
    params={
      'body':{'lowercase':True,'norm':'l2','token_pattern':r'(?u)\b\w\w+\b'},
      'semantic_word':{'lowercase':True,'norm':'l2','ngram_range':(1,2),'sublinear_tf':True,'strip_accents':'unicode'},
      'semantic_char':{'lowercase':True,'norm':'l2','analyzer':'char_wb','ngram_range':(3,5),'sublinear_tf':True},
    }
    if state_text:
        s=json.loads(state_text)
        if s.get('schema_version')!=2:raise ValueError('Unsupported TF-IDF JSON schema')
        if s.get('descriptions_sha256')!=sha256(json.dumps(ASSETS['DESCRIPTIONS'],sort_keys=True)):raise ValueError('Semantic descriptions differ from saved TF-IDF state')
        return {k:FrozenVector(v['params'],state=v) for k,v in s['models'].items()},s
    models={k:FrozenVector(v,list(reference_texts) if k=='body' else descriptions) for k,v in params.items()}
    state={'schema_version':2,'body_reference_sha256':sha256(json.dumps(list(reference_texts),ensure_ascii=False)), 'body_reference_documents':len(reference_texts),'descriptions_sha256':sha256(json.dumps(ASSETS['DESCRIPTIONS'],sort_keys=True)), 'semantic_fit_scope':'fixed_descriptions_only','models':{k:v.state() for k,v in models.items()}}
    return models,state

def models_for(rows,args):
    state_text=Path(args.tfidf_state_in).read_text('utf-8') if args.tfidf_state_in else ''
    refs=read_csv(args.reference_csv)[0] if args.reference_csv else rows
    texts=tuple(clean_text(markup(r)) for r in refs)
    models,state=_fit(texts,state_text)
    if args.tfidf_state_out:
        dest=Path(args.tfidf_state_out);payload=json.dumps(state,sort_keys=True,ensure_ascii=False,indent=2)
        if dest.exists() and dest.read_text('utf-8')!=payload and not args.overwrite:raise FileExistsError('Different existing TF-IDF state: '+str(dest))
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(payload,encoding='utf-8')
    return models,state
