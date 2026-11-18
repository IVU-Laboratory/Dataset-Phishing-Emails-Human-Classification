"""Checks that release data, catalog, method descriptions and audit constraints agree."""
import json,unittest
from pathlib import Path
from collections import Counter
from feature_spec import ENTRIES,COLUMNS
from generate_dictionary import render
ROOT=Path(__file__).resolve().parents[1]
class ReleaseConsistencyTests(unittest.TestCase):
    def test_single_method_for_every_judgment_field(self):
        methods=Counter(e['acquisition_method'] for e in ENTRIES)
        self.assertEqual(methods,{'human_in_the_loop':54,'deterministic':81,'study_metadata':7})
        judged=[e for e in ENTRIES if e['acquisition_method']=='human_in_the_loop']
        self.assertEqual(len({e['review_protocol'] for e in judged}),1)
        self.assertNotIn('current_status',ENTRIES[0])
        self.assertNotIn('previously annotated',render().lower())
        self.assertEqual(render().count('LLM-assisted Human-in-the-Loop annotation'),54)
    def test_inventory_does_not_fake_human_validation(self):
        doc=json.loads((ROOT/'assets/evidence_inventory.json').read_text('utf-8'))
        self.assertEqual(doc['methods']['human_in_the_loop'],54)
        self.assertEqual(doc['recorded_model_readings']['field_count'],23)
        self.assertFalse(doc['full_human_adjudication_verified_for_distributed_matrix'])
    def test_release_is_explicitly_baseline(self):
        status=json.loads((ROOT/'release/RELEASE_STATUS.json').read_text('utf-8'))
        self.assertEqual(status['column_count'],len(COLUMNS))
        self.assertEqual(status['complete_review_rows_required'],1944)
        self.assertFalse(status['reviewer_pair_evidence_complete_for_all_54_fields'])
        self.assertIn('baseline',status['status'])
if __name__=='__main__': unittest.main()
