"""Evidence-driven tests for the two macro acquisition methods and HITL review gate."""
import csv,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from feature_spec import ENTRIES,COLUMNS
from coded_prompts import CODED_NAMES,BOOLEAN,COUNT,CATEGORICAL,LENSES
from coded_engine import source_annotations,source_text,check_one_vote,aggregate,source_sha256,recorded_votes
from tools.human_annotation_review import JUDGMENT_FIELDS,load_review,calculate_report,apply_consensus
from tools.make_review_template import main as make_template
from core import read_csv,Config
from run_pipeline import main as build


def vote():
    return {k:(CATEGORICAL[k][0] if k in CATEGORICAL else False if k in BOOLEAN else 0) for k in CODED_NAMES}

class UnifiedHitlTests(unittest.TestCase):
    def test_catalog_method_count(self):
        from collections import Counter
        self.assertEqual(Counter(e['acquisition_method'] for e in ENTRIES),
             {'study_metadata':7,'deterministic':81,'human_in_the_loop':54})
        self.assertEqual(len(JUDGMENT_FIELDS),54)
        self.assertTrue(set(JUDGMENT_FIELDS).issubset(COLUMNS))
    def test_baseline_cue_values_are_imported_not_inferred(self):
        rows,_,_=read_csv(ROOT/'data/emails.csv')
        values=source_annotations(rows)
        self.assertEqual(len(values),36)
        self.assertEqual(set(values[0]),set(CODED_NAMES))
        self.assertEqual(values[0]['design_unprofessional'],'True')
        self.assertEqual(values[0]['topic'],'Payment required')
    def test_untrusted_source_excludes_ground_truth_and_existing_labels(self):
        r={'id':'1','from_name':'M','from_email':'m@example.test','subject':'Hello',
           'content':'<p>Read your email please.</p>','phishing':'SECRETDATA',
           'design_unprofessional':'SECRETEXISTINGJUDGMENT'}
        txt=source_text(r)
        self.assertIn('Read your email',txt)
        self.assertNotIn('SECRETDATA',txt)
        self.assertNotIn('SECRETEXISTINGJUDGMENT',txt)
    def test_three_votes_majority_and_missing(self):
        v=vote();v2=dict(v);v3=dict(v)
        v3['spelling_errors_count']=2
        doc={'items':[{'id':'x','passes':[v,v2,v3]}]}
        self.assertEqual(aggregate([{'id':'x'}],doc)[0]['spelling_errors_count'],0)
        v['spelling_errors_count']=0;v2['spelling_errors_count']=1;v3['spelling_errors_count']=2
        self.assertIsNone(aggregate([{'id':'x'}],doc)[0]['spelling_errors_count'])
        with self.assertRaises(ValueError):check_one_vote({**vote(),'design_unprofessional':1})
    def test_31_votes_require_actual_source_sha_match(self):
        rows=[{'id':'x','from_name':'M','from_email':'m@example.test','subject':'S','content':'<p>hello</p>'}]
        item={'id':'x','subject':'S','source_sha256':source_sha256(rows[0]),
              'passes':[vote(),vote(),vote()]}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'votes.json'
            p.write_text(json.dumps({'metadata':{'schema_version':'coded_votes_v1'},'items':[item]}))
            cfg=SimpleNamespace(coded_votes_file=str(p))
            self.assertEqual(recorded_votes(rows,cfg)['items'][0]['id'],'x')
            rows[0]['subject']='CHANGED'
            with self.assertRaises(ValueError):recorded_votes(rows,cfg)
    def test_template_has_1944_empty_reviewer_cells(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'grid.csv'
            make_template([str(ROOT/'release/EmailFeatures.csv'),str(target)])
            with target.open(encoding='utf-8-sig',newline='') as f:
                data=list(csv.DictReader(f,delimiter=';'))
            self.assertEqual(len(data),1944)
            self.assertTrue(all(not r['reviewer_a'] and not r['reviewer_b'] and not r['consensus'] and not r['existing_value'] for r in data))
            self.assertEqual(data[0]['feature'],'topic')
            self.assertTrue(any(r['feature']=='sem_urgency_final' and r['llm_proposal'] for r in data))
            self.assertTrue(all((r['llm_proposal']=='' for r in data if r['feature']=='topic')))
    def test_incomplete_review_refuses_validated_dataset(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'grid.csv'
            make_template([str(ROOT/'release/EmailFeatures.csv'),str(target)])
            indexed=load_review(target,[str(x) for x in range(1,37)])
            self.assertEqual(calculate_report(indexed)['status'],'human_review_pending')
            with self.assertRaises(ValueError):apply_consensus(COLUMNS,[{'id':'1',**{f:'' for f in COLUMNS if f!='id'}}],indexed)
    def test_none_mode_exposes_not_done(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'blank.xlsx'
            build([str(ROOT/'data/emails.csv'),str(target),'--source','csv',
                '--coded-method','none','--semantic-method','none'])
            from openpyxl import load_workbook
            wb=load_workbook(target,read_only=True,data_only=True)
            fields=[x.value for x in wb.active[1]]
            values=list(next(wb.active.iter_rows(min_row=2,max_row=2,values_only=True)))
            for f in JUDGMENT_FIELDS:self.assertIsNone(values[fields.index(f)])
            self.assertEqual(values[fields.index('phishing')],0)
            wb.close()
    def test_recorded_without_votes_file_fails_not_fabricates(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):build([str(ROOT/'data/emails.csv'),str(Path(d)/'new.xlsx'),
                '--source','csv','--coded-method','recorded'])

if __name__=='__main__':unittest.main()
