import csv,unittest,tempfile,subprocess,sys,json,os
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from feature_spec import NAMES,GROUPS
from run_pipeline import main
from core import read_csv
from semantic_feature_extractor import recorded_votes
from types import SimpleNamespace
import hashlib

class CurationTests(unittest.TestCase):
    def test_catalog_integrity(self):
        self.assertEqual(len(NAMES),142)
        self.assertEqual(len(set(NAMES)),142)
        previous=json.loads((ROOT/'curation_555.json').read_text())
        self.assertEqual(len(previous['all_columns']),555)
        self.assertEqual(sum(x['decision']=='INCLUDED' for x in previous['all_columns']),142)
        self.assertEqual(len(json.loads((ROOT/'feature_schema.json').read_text())),142)

    def test_recorded_source_and_one_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'one_sheet.xlsx';csv_path=Path(tmp)/'one_sheet.csv'
            main([str(ROOT/'data/emails_data_only.csv'),str(out),
                  '--source','zip','--html-zip',str(ROOT/'data/emails.zip'),
                  '--html-map',str(ROOT/'assets/study_html_mapping.csv'),
                  '--semantic-method','recorded','--votes-file',str(ROOT/'assets/recorded_semantic_votes.json'),
                  '--csv-output',str(csv_path)])
            wb=load_workbook(out,read_only=True,data_only=True)
            self.assertEqual(wb.sheetnames,['EmailFeatures'])
            ws=wb.active
            self.assertEqual((ws.max_row,ws.max_column),(37,142))
            self.assertEqual([c.value for c in next(ws.iter_rows(max_row=1))],NAMES)
            all_data=list(ws.iter_rows(min_row=2,values_only=True))
            self.assertEqual(len(all_data),36)
            self.assertEqual(sum(int(row[NAMES.index('phishing')]) for row in all_data),18)
            for r in all_data:
                self.assertEqual(type(r[NAMES.index('sem_urgency_final')]),int)
            wb.close()
            import csv
            with csv_path.open(encoding='utf-8-sig',newline='') as h:
                data=list(csv.DictReader(h,delimiter=';'))
            self.assertEqual(len(data),36)
            self.assertEqual(list(data[0]),NAMES)
            expected=(ROOT/'assets/expected_selected_csv_sha256.txt').read_text().strip()
            self.assertEqual(hashlib.sha256(csv_path.read_bytes()).hexdigest(),expected)

    def test_static_semantics_not_fake_rating(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'local.xlsx'
            main([str(ROOT/'data/emails_data_only.csv'),str(out),'--source','csv','--semantic-method','static'])
            wb=load_workbook(out,read_only=True,data_only=True)
            vals=list(wb.active.iter_rows(min_row=2,values_only=True))
            for r in vals:
                self.assertIsNone(r[NAMES.index('sem_urgency_final')])
                self.assertIsNotNone(r[NAMES.index('lex_urgency_count')])
            wb.close()

    def test_no_links_are_missing_not_zero_url_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'minimal.csv';out=Path(tmp)/'minimal.xlsx'
            with p.open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['id','subject','content','from_email'],delimiter=';')
                w.writeheader();w.writerow({'id':'new-1','subject':'Hi','content':'<html><body>Hello.</body></html>','from_email':'x@example.test'})
            main([str(p),str(out),'--source','csv','--semantic-method','static'])
            wb=load_workbook(out,read_only=True,data_only=True)
            values=next(wb.active.iter_rows(min_row=2,values_only=True))
            self.assertEqual(values[NAMES.index('link_count')],0)
            self.assertIsNone(values[NAMES.index('url_length_max')])
            self.assertIsNone(values[NAMES.index('sem_urgency_final')])
            wb.close()

    def test_mocked_future_openai_votes(self):
        import semantic_features
        from unittest.mock import patch
        from semantic_feature_extractor import FEATURES,DIMENSIONS,BINARY
        vote={k:(2 if k in DIMENSIONS else 0 if k in BINARY else 'neu') for k in FEATURES}
        row={'id':'test','subject':'Example','content':'<p>Example only.</p>'}
        cfg=SimpleNamespace(semantic_method='openai',model='test-stub',votes_file='',timeout=5,retries=0,max_characters=1000)
        with patch.object(semantic_features,'openai_votes',return_value=[([vote,vote,vote],{'evidence_excerpt':'Example','brief_rationale':'stub'})]):
            v=semantic_features.compute([row],cfg)[0]
        self.assertEqual(len(v),23)
        self.assertEqual(v['sem_urgency_final'],2)
        self.assertEqual(v['sem_pp_scarcity_final'],0)
        self.assertEqual(v['sem_sentiment_final'],'neu')

    def test_invalid_replay_detected(self):
        from core import Config
        from prepare_sources import resolve_explicit_sources
        rows,_,_=read_csv(ROOT/'data/emails_data_only.csv')
        cfg=Config(html_zip=str(ROOT/'data/emails.zip'),html_map=str(ROOT/'assets/study_html_mapping.csv'),source='zip')
        resolve_explicit_sources(rows,cfg)
        rows[0]['subject']='a changed subject'
        with self.assertRaises(ValueError):
            recorded_votes(rows,SimpleNamespace(votes_file=str(ROOT/'assets/recorded_semantic_votes.json'),votes=3))

if __name__=='__main__':unittest.main()
