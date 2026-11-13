"""Extra release QA: participant joins and human annotation cannot silently fabricate values."""
import csv,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from email_features.tools.validate_participant_join import verify_keys,perform_join
from email_features.tools.human_annotation_review import valid_label,calculate_report,apply_consensus
from email_features.semantic_prompts import DIMENSIONS,BINARY,FEATURES

class ReleaseSafetyTests(unittest.TestCase):
    def test_many_to_one_participant_join(self):
        email=[{'id':'01','body_words':'4'},{'id':'02','body_words':'11'}]
        response=[{'participant_id':'p1','email_id':'01','clicked':'1'},
                  {'participant_id':'p2','email_id':'01','clicked':'0'},
                  {'participant_id':'p1','email_id':'02','clicked':'1'}]
        q=verify_keys(email,response)
        self.assertEqual((q['email_stimuli'],q['matched_response_records']),(2,3))
        fields, rows=perform_join(['id','body_words'],email,['participant_id','email_id','clicked'],response)
        self.assertEqual(len(rows),3)
        self.assertEqual([r['stimulus_body_words'] for r in rows],['4','4','11'])
        self.assertIn('stimulus_body_words',fields)
    def test_join_prefix_is_configurable(self):
        email=[{'id':'01','body_words':'4'}]
        response=[{'email_id':'01'}]
        fields,rows=perform_join(['id','body_words'],email,['email_id'],response,prefix='')
        self.assertEqual((fields,rows[0]['body_words']),(['email_id','body_words'],'4'))
        fields,_=perform_join(['id','body_words'],email,['email_id'],response,prefix='x_')
        self.assertIn('x_body_words',fields)
        with self.assertRaises(ValueError):perform_join(['id','email_id'],email,['email_id'],response,prefix='')
    def test_unknown_foreign_key_must_fail(self):
        email=[{'id':'01','value':'2'}]
        response=[{'email_id':'1'}]
        self.assertEqual(verify_keys(email,response)['unmatched_response_records'],1)
        with self.assertRaises(ValueError):perform_join(['id','value'],email,['email_id'],response)
    def test_duplicate_email_ids_fail(self):
        with self.assertRaises(ValueError):verify_keys([{'id':'1'},{'id':'1'}],[{'email_id':'1'}])
    def test_review_values_checked(self):
        self.assertTrue(valid_label('urgency','4'))
        self.assertFalse(valid_label('urgency','5'))
        self.assertTrue(valid_label('pp_authority','0'))
        self.assertFalse(valid_label('pp_authority','2'))
        self.assertTrue(valid_label('sentiment','neu'))
        self.assertFalse(valid_label('sentiment','neutral'))
    def test_missing_human_labels_never_claimed_validated(self):
        review={('1',f):{'id':'1','feature':f,'reviewer_a':'','reviewer_b':'','consensus':''} for f in FEATURES}
        report=calculate_report(review)
        self.assertEqual(report['status'],'human_review_pending')
        with self.assertRaises(ValueError):apply_consensus(['id']+['sem_'+n+'_final' for n in FEATURES],
          [{'id':'1'}],review)
    def test_per_category_kappa_and_consensus(self):
        review={('1',f):{'id':'1','feature':f,
              'reviewer_a':('2' if f in DIMENSIONS else '0' if f in BINARY else 'neu'),
              'reviewer_b':('2' if f in DIMENSIONS else '0' if f in BINARY else 'neu'),
              'consensus':('2' if f in DIMENSIONS else '0' if f in BINARY else 'neu')}
              for f in FEATURES}
        report=calculate_report(review)
        self.assertEqual(report['status'],'human_review_complete')
        self.assertEqual(report['disagreements_before_adjudication'],0)
        inp={'id':'1', **{'sem_'+n+'_final':'' for n in FEATURES}}
        out=apply_consensus(list(inp),[inp],review)
        self.assertEqual(out[0]['sem_urgency_final'],'2')

if __name__=='__main__':unittest.main()
