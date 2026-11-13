"""Regression and schema tests for the published email-feature dataset."""
import csv,hashlib,importlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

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

    def test_csv_schema_and_reference_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            csvfile=Path(tmp)/'feature_matrix.csv'
            main([str(ROOT/'data/raw/emails.csv'),str(csvfile),
                '--source','zip','--html-zip',str(ROOT/'data/raw/emails.zip'),
                '--html-map',str(ROOT/'data/external/html_mapping.csv'),
                '--semantic-method','recorded'])
            with csvfile.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f,delimiter=',')
                self.assertEqual(reader.fieldnames,COLUMNS)
                self.assertEqual(len(list(reader)),36)
            expected=(ROOT/'tests/fixtures/expected_csv_sha256.txt').read_text().strip()
            self.assertEqual(hashlib.sha256(csvfile.read_bytes()).hexdigest(),expected)

    def test_staged_pipeline_reproduces_reference_csv(self):
        from email_features.stages import prepare,annotate,family,assemble
        from email_features.stages.interim import read_json
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);emails=tmp/'emails.json';labels=tmp/'labels.json';feats=tmp/'features'
            prepare.main([str(ROOT/'data/raw/emails.csv'),str(emails),'--source','zip',
                '--html-zip',str(ROOT/'data/raw/emails.zip'),
                '--html-map',str(ROOT/'data/external/html_mapping.csv')])
            annotate.main([str(emails),str(labels),'--method','recorded',
                '--votes-file',str(ROOT/'data/external/semantic_votes.json')])
            for name in family.module_names():
                extra=['--semantic-labels',str(labels)] if name in family.SEMANTIC else []
                family.main([name,str(emails),str(feats/(name+'.json')),*extra])
            # Interim files are lossless: what is stored equals what was computed in memory.
            self.assertEqual(read_json(emails)['rows'],self.rows)
            direct=extract(self.rows,Config(semantic_method='recorded',
                votes_file=str(ROOT/'data/external/semantic_votes.json')))
            stored=assemble.assemble(read_json(emails)['rows'],feats)
            self.assertEqual(stored,direct)
            for a,b in zip(stored,direct):self.assertEqual(list(a),list(b))
            out=tmp/'EmailFeatures.csv'
            assemble.main([str(emails),str(feats),str(out)])
            expected=(ROOT/'tests/fixtures/expected_csv_sha256.txt').read_text().strip()
            self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(),expected)

    def test_contextual_family_requires_annotation_labels(self):
        from email_features.stages import family
        with self.assertRaises(SystemExit):
            family.main(['persuasion','unused.json','unused_out.json'])

    def test_csv_float_precision_is_a_parameter(self):
        from email_features.pipeline import export_csv
        row={'id':'1','sentiment_valence':0.123456789}
        with tempfile.TemporaryDirectory() as tmp:
            default=Path(tmp)/'default.csv';short=Path(tmp)/'short.csv'
            export_csv([row],default);export_csv([row],short,precision=3)
            with default.open(encoding='utf-8-sig',newline='') as f:self.assertEqual(next(csv.DictReader(f,delimiter=','))['sentiment_valence'],'0.12345679')
            with short.open(encoding='utf-8-sig',newline='') as f:self.assertEqual(next(csv.DictReader(f,delimiter=','))['sentiment_valence'],'0.123')

    def test_source_size_limits_come_from_config(self):
        for field,message in (('max_html_bytes','HTML file too large'),('max_archive_bytes','uncompressed limit')):
            cfg=Config(source='zip',html_zip=str(ROOT/'data/raw/emails.zip'),
                html_map=str(ROOT/'data/external/html_mapping.csv'),**{field:10})
            with self.subTest(limit=field),self.assertRaisesRegex(ValueError,message):
                resolve_explicit_sources([r.copy() for r in self.rows],cfg)

    def test_standalone_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            outfile=Path(tmp)/'urls.csv'
            job=subprocess.run([sys.executable,'-m','email_features.features.urls',str(ROOT/'data/raw/emails.csv'),str(outfile),
                '--source','zip','--html-zip',str(ROOT/'data/raw/emails.zip'),
                '--html-map',str(ROOT/'data/external/html_mapping.csv')],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(job.returncode,0,msg=job.stdout+'\n'+job.stderr)
            with outfile.open(encoding='utf-8-sig',newline='') as f:
                data=list(csv.DictReader(f,delimiter=','))
            self.assertEqual(len(data),36)
            self.assertEqual(list(data[0]),['id']+FAMILIES['URL syntax and destination cues'])

    def test_no_links_have_missing_url_lengths(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp=Path(tmp)/'a.csv';out=Path(tmp)/'out.csv'
            with inp.open('w',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['id','subject','content','from_email'],delimiter=',')
                w.writeheader();w.writerow({'id':'new-1','subject':'Hello','content':'<html><body>Hi there.</body></html>','from_email':'a@example.test'})
            main([str(inp),str(out),'--source','csv','--semantic-method','static'])
            with out.open(encoding='utf-8-sig',newline='') as f:
                data=next(csv.DictReader(f,delimiter=','))
            self.assertEqual(data['link_count'],'0')
            self.assertEqual(data['url_length_max'],'')
            self.assertEqual(data['sem_urgency_final'],'')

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
