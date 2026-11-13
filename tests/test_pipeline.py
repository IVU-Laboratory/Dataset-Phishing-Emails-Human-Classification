"""Regression and schema tests for the published email-feature dataset."""
import csv,hashlib,importlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
from email_features.core import Config,read_csv
from email_features.feature_spec import ENTRIES,COLUMNS,FAMILIES,MODULES
from email_features.pipeline import main,extract
from email_features.input_sources import resolve_explicit_sources
from email_features.dictionary import render
from email_features.semantic_engine import recorded_votes
from email_features.semantic_prompts import FEATURES,DIMENSIONS,BINARY

class EmailFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,_,_=read_csv(ROOT/'data/raw/emails.csv')
        cls.config=Config(source='zip',html_zip=str(ROOT/'data/raw/emails.zip'),
             html_map=str(ROOT/'data/external/html_mapping.csv'),semantic_method='recorded',
             votes_file=str(ROOT/'data/external/semantic_votes.json'))
        resolve_explicit_sources(cls.rows,cls.config)

    def test_schema_and_dictionary_are_one_order(self):
        self.assertEqual(len(COLUMNS),142)
        self.assertEqual(len(COLUMNS),len(set(COLUMNS)))
        self.assertEqual(COLUMNS,[item['name'] for item in ENTRIES])
        self.assertEqual(set(COLUMNS),{name for names in FAMILIES.values() for name in names})
        dictionary=render()
        documented=[line.split('`')[1] for line in dictionary.splitlines() if line.startswith('| `')]
        self.assertEqual(documented,COLUMNS)
        self.assertEqual(dictionary,(ROOT/'docs/FEATURE_DICTIONARY.md').read_text('utf-8'))

    def test_module_outputs_are_exactly_declared(self):
        cfg=self.config
        for module_name in dict.fromkeys(MODULES.values()):
            with self.subTest(module=module_name):
                names=[v for k in FAMILIES if MODULES[k]==module_name for v in FAMILIES[k]]
                values=importlib.import_module(module_name).compute(self.rows,cfg)
                self.assertEqual(len(values),36)
                self.assertTrue(all(set(v)==set(names) for v in values))

    def test_single_sheet_and_reference_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            xlsx=Path(tmp)/'feature_matrix.xlsx';csvfile=Path(tmp)/'feature_matrix.csv'
            main([str(ROOT/'data/raw/emails.csv'),str(xlsx),
                '--source','zip','--html-zip',str(ROOT/'data/raw/emails.zip'),
                '--html-map',str(ROOT/'data/external/html_mapping.csv'),
                '--semantic-method','recorded','--csv-output',str(csvfile)])
            x=load_workbook(xlsx,read_only=True,data_only=True)
            self.assertEqual(x.sheetnames,['EmailFeatures'])
            self.assertEqual((x.active.max_row,x.active.max_column),(37,142))
            self.assertEqual([cell.value for cell in next(x.active.iter_rows(max_row=1))],COLUMNS)
            x.close()
            expected=(ROOT/'tests/fixtures/expected_csv_sha256.txt').read_text().strip()
            self.assertEqual(hashlib.sha256(csvfile.read_bytes()).hexdigest(),expected)

    def test_standalone_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            outfile=Path(tmp)/'urls.csv'
            job=subprocess.run([sys.executable,'-m','email_features.features.urls',str(ROOT/'data/raw/emails.csv'),str(outfile),
                '--source','zip','--html-zip',str(ROOT/'data/raw/emails.zip'),
                '--html-map',str(ROOT/'data/external/html_mapping.csv')],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(job.returncode,0,msg=job.stdout+'\n'+job.stderr)
            with outfile.open(encoding='utf-8-sig',newline='') as f:
                data=list(csv.DictReader(f,delimiter=';'))
            self.assertEqual(len(data),36)
            self.assertEqual(list(data[0]),['id']+FAMILIES['URL syntax and destination cues'])

    def test_no_links_have_missing_url_lengths(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp=Path(tmp)/'a.csv';out=Path(tmp)/'a.xlsx'
            with inp.open('w',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['id','subject','content','from_email'],delimiter=';')
                w.writeheader();w.writerow({'id':'new-1','subject':'Hello','content':'<html><body>Hi there.</body></html>','from_email':'a@example.test'})
            main([str(inp),str(out),'--source','csv','--semantic-method','static'])
            workbook=load_workbook(out,read_only=True,data_only=True)
            data=next(workbook.active.iter_rows(min_row=2,values_only=True))
            self.assertEqual(data[COLUMNS.index('link_count')],0)
            self.assertIsNone(data[COLUMNS.index('url_length_max')])
            self.assertIsNone(data[COLUMNS.index('sem_urgency_final')])
            workbook.close()

    def test_modified_email_refuses_recorded_annotations(self):
        rows=[r.copy() for r in self.rows]
        rows[0]['subject']='A changed subject'
        with self.assertRaises(ValueError):
            recorded_votes(rows,SimpleNamespace(votes_file=str(ROOT/'data/external/semantic_votes.json'),votes=3))

    def test_semantic_majority_and_missing_tie(self):
        from email_features.semantic_engine import aggregate_semantic_labels
        vote={key:(2 if key in DIMENSIONS else 0 if key in BINARY else 'neu') for key in FEATURES}
        second=dict(vote);third=dict(vote)
        third['urgency']=4
        output=aggregate_semantic_labels([{'id':'sample'}],[([vote,second,third],{})])[0]
        self.assertEqual(len(output),23)
        self.assertEqual(output['sem_urgency_final'],2)
        self.assertEqual(output['sem_pp_authority_final'],0)
        other=[dict(vote),dict(vote),dict(vote)]
        other[0]['urgency']=0;other[1]['urgency']=1;other[2]['urgency']=4
        self.assertIsNone(aggregate_semantic_labels([{'id':'sample'}],[(other,{})])[0]['sem_urgency_final'])

    def test_api_interface_mock_no_live_requests(self):
        import email_features.semantic_runtime as semantic
        fake={key:(2 if key in DIMENSIONS else 0 if key in BINARY else 'neu') for key in FEATURES}
        row={'id':'sample','subject':'An example','content':'<p>Message content.</p>'}
        cfg=Config(semantic_method='openai',model='stub')
        with patch.object(semantic,'openai_votes',return_value=[([fake,fake,fake],{})]) as calls:
            from email_features.features.semantic_dimensions import compute as sem_dim
            from email_features.features.persuasion import compute as sem_pp
            from email_features.features.emotions import compute as sem_et
            batch=[row]
            results=sem_dim(batch,cfg)
            _=sem_pp(batch,cfg);_=sem_et(batch,cfg)
        self.assertEqual(calls.call_count,1)
        self.assertEqual(results[0]['sem_urgency_final'],2)

if __name__=='__main__':unittest.main()
