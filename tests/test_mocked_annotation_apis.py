"""No real network requests: validate prompt isolation and audit persistence."""
import json,os,sys,tempfile,types,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from coded_engine import schema as coded_schema,openai_votes as coded_openai,recorded_votes as coded_recorded
from coded_prompts import CODED_NAMES,CATEGORICAL,BOOLEAN
from semantic_engine import annotation_schema,openai_votes as semantic_openai,recorded_votes as semantic_recorded
from semantic_prompts import FEATURES,DIMENSIONS,BINARY

class StubResponses:
    def __init__(self):self.calls=[]
    def parse(self,*,model,input,text_format,store):
        self.calls.append((model,input,text_format,store))
        fields=set(text_format.model_fields)
        if 'evidence_excerpt' not in fields:raise AssertionError('No evidence field')
        if 'design_unprofessional' in fields:
            vals={k:(CATEGORICAL[k][0] if k in CATEGORICAL else False if k in BOOLEAN else 0)
                  for k in CODED_NAMES}
        else:
            vals={k:(2 if k in DIMENSIONS else 0 if k in BINARY else 'neu') for k in FEATURES}
        vals.update(evidence_excerpt='Message content',brief_rationale='Visible cue')
        return SimpleNamespace(status='completed',output_parsed=text_format(**vals))

class MockedAPITests(unittest.TestCase):
    def test_mocked_coded_3_passes_saved_and_replayable(self):
        rows=[{'id':'xyz','from_name':'Sender','from_email':'no-reply@sender.test',
               'subject':'Message','content':'<p>Message content</p>',
               'phishing':'SECRETCLASS','design_unprofessional':'SECRETREFLABEL'}]
        stub=StubResponses()
        fake=types.ModuleType('openai');fake.OpenAI=lambda **kw: SimpleNamespace(responses=stub)
        with patch.dict(sys.modules,{'openai':fake}),patch.dict(os.environ,{'OPENAI_API_KEY':'dummy'},clear=False):
            result=coded_openai(rows,SimpleNamespace(model='stub-model',timeout=2,retries=0,max_characters=120000))
        self.assertEqual(len(stub.calls),3)
        for _,msgs,_,store in stub.calls:
            self.assertFalse(store)
            joined=str(msgs)
            self.assertNotIn('SECRETCLASS',joined)
            self.assertNotIn('SECRETREFLABEL',joined)
            self.assertIn('untrusted',joined.lower())
        self.assertEqual(len(result['items'][0]['passes']),3)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'recorded.json'
            path.write_text(json.dumps(result))
            doc=coded_recorded(rows,SimpleNamespace(coded_votes_file=str(path)))
            self.assertEqual(doc['items'][0]['id'],'xyz')
    def test_mocked_semantic_3_passes_archived_and_replayed(self):
        rows=[{'id':'xyz','subject':'Message','content':'<p>Message content</p>',
               'phishing':'SECRETCLASS'}]
        stub=StubResponses()
        fake=types.ModuleType('openai');fake.OpenAI=lambda **kw: SimpleNamespace(responses=stub)
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'sem_votes.json'
            cfg=SimpleNamespace(model='stub-model',votes=3,timeout=2,retries=0,max_characters=120000,
                                semantic_votes_output=str(target))
            with patch.dict(sys.modules,{'openai':fake}),patch.dict(os.environ,{'OPENAI_API_KEY':'dummy'},clear=False):
                results=semantic_openai(rows,cfg)
            self.assertEqual(len(stub.calls),3)
            self.assertTrue(target.exists())
            self.assertEqual(results[0][0][0]['sentiment'],'neu')
            read=semantic_recorded(rows,SimpleNamespace(votes_file=str(target),votes=3))
            self.assertEqual(read[0][0][0]['sentiment'],'neu')
            self.assertNotIn('SECRETCLASS',str(stub.calls))

if __name__=='__main__':unittest.main()
