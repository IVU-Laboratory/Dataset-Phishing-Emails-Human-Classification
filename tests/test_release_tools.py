"""QA for joins and the full 54-field HITL human-audit contract."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.validate_participant_join import verify_keys,perform_join
from tools.human_annotation_review import valid_label,calculate_report,apply_consensus,JUDGMENT_FIELDS
from coded_prompts import CATEGORICAL,BOOLEAN,COUNT
from semantic_prompts import DIMENSIONS,BINARY,FEATURES


def choice(field):
    if field in CATEGORICAL:return CATEGORICAL[field][0]
    if field in BOOLEAN:return 'False'
    if field in COUNT:return '0'
    k=field[4:-6]
    return '2' if k in DIMENSIONS else '0' if k in BINARY else 'neu'

class ReleaseSafetyTests(unittest.TestCase):
    def test_many_to_one_participant_join(self):
        email=[{'id':'01','body_words':'4'},{'id':'02','body_words':'11'}]
        response=[{'participant_id':'p1','email_id':'01','clicked':'1'},
                  {'participant_id':'p2','email_id':'01','clicked':'0'},
                  {'participant_id':'p1','email_id':'02','clicked':'1'}]
        q=verify_keys(email,response)
        self.assertEqual((q['email_stimuli'],q['matched_response_records']),(2,3))
        fields,rows=perform_join(['id','body_words'],email,['participant_id','email_id','clicked'],response)
        self.assertEqual(len(rows),3)
        self.assertEqual([r['stimulus_body_words'] for r in rows],['4','4','11'])
    def test_unknown_foreign_key_must_fail(self):
        email=[{'id':'01','value':'2'}];response=[{'email_id':'1'}]
        self.assertEqual(verify_keys(email,response)['unmatched_response_records'],1)
        with self.assertRaises(ValueError):perform_join(['id','value'],email,['email_id'],response)
    def test_duplicate_email_ids_fail(self):
        with self.assertRaises(ValueError):verify_keys([{'id':'1'},{'id':'1'}],[{'email_id':'1'}])
    def test_review_values_checked(self):
        self.assertTrue(valid_label('urgency','4'))
        self.assertFalse(valid_label('urgency','5'))
        self.assertTrue(valid_label('pp_authority','0'))
        self.assertFalse(valid_label('sentiment','neutral'))
        self.assertTrue(valid_label('design_unprofessional','False'))
        self.assertFalse(valid_label('design_unprofessional','perhaps'))
        self.assertTrue(valid_label('spelling_errors_count','11'))
        self.assertFalse(valid_label('spelling_errors_count','-1'))
        self.assertTrue(valid_label('topic','Gift card'))
    def test_missing_human_labels_never_claimed_validated(self):
        review={('1',f):{'id':'1','feature':f,'reviewer_a':'','reviewer_b':'','consensus':''} for f in JUDGMENT_FIELDS}
        report=calculate_report(review)
        self.assertEqual(report['status'],'human_review_pending')
        with self.assertRaises(ValueError):apply_consensus(['id']+list(JUDGMENT_FIELDS),[{'id':'1'}],review)
    def test_per_category_kappa_and_consensus(self):
        review={('1',f):{'id':'1','feature':f,'reviewer_a':choice(f),'reviewer_b':choice(f),'consensus':choice(f)} for f in JUDGMENT_FIELDS}
        report=calculate_report(review)
        self.assertEqual(report['status'],'human_review_complete')
        self.assertEqual(report['disagreements_before_adjudication'],0)
        self.assertEqual(report['n_independently_double_coded'],54)
        inp={'id':'1',**{f:'' for f in JUDGMENT_FIELDS}}
        out=apply_consensus(list(inp),[inp],review)
        self.assertEqual(out[0]['sem_urgency_final'],2)
        self.assertEqual(out[0]['design_unprofessional'],'False')
    def test_dissent_requires_no_fabrication(self):
        review={('1',f):{'id':'1','feature':f,'reviewer_a':choice(f),'reviewer_b':choice(f),'consensus':choice(f)} for f in JUDGMENT_FIELDS}
        review[('1','sem_urgency_final')]['reviewer_b']='4'
        report=calculate_report(review)
        self.assertEqual(report['disagreements_before_adjudication'],1)
        self.assertAlmostEqual(report['pre_adjudication_observed_agreement'],round(53/54,6))

if __name__=='__main__':unittest.main()
