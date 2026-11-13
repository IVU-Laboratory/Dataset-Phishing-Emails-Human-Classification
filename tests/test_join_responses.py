"""The final `join_responses` stage: pivot x users x email features."""
import unittest
from email_features.stages.join_responses import join_responses

PIVOT = (['ID', 'user_id', 'user_confidence', 'email_id'],
         [{'ID': '10', 'user_id': '1', 'user_confidence': '5', 'email_id': '7'},
          {'ID': '11', 'user_id': '1', 'user_confidence': '5', 'email_id': '7'},  # duplicate pair, kept
          {'ID': '12', 'user_id': '2', 'user_confidence': '3', 'email_id': '8'}])
USERS = (['user_id', 'age'],
         [{'user_id': '1', 'age': '30'}, {'user_id': '2', 'age': '40'}, {'user_id': '3', 'age': '50'}])
FEATURES = (['id', 'phishing'], [{'id': '7', 'phishing': '1'}, {'id': '8', 'phishing': '0'}])


class JoinResponsesTests(unittest.TestCase):
    def test_default_prefixes_keep_every_pivot_row(self):
        fields, rows, report = join_responses(PIVOT, USERS, FEATURES)
        self.assertEqual(fields, ['ID', 'user_id', 'user_confidence', 'email_id', 'user_age', 'stimulus_phishing'])
        self.assertEqual([(r['ID'], r['user_age'], r['stimulus_phishing']) for r in rows],
                         [('10', '30', '1'), ('11', '30', '1'), ('12', '40', '0')])
        self.assertEqual((report['joined_rows'], report['joined_columns']), (3, 6))
        self.assertEqual(report['users_without_responses'], ['3'])
        self.assertEqual(report['duplicate_user_email_pairs'],
                         [{'user_id': '1', 'email_id': '7', 'rows': 2, 'pivot_ids': ['10', '11']}])

    def test_empty_prefixes(self):
        fields, rows, _ = join_responses(PIVOT, USERS, FEATURES, user_prefix='', stimulus_prefix='')
        self.assertEqual(fields[-2:], ['age', 'phishing'])
        self.assertEqual(rows[2]['phishing'], '0')

    def test_pivot_prefix_renames_pivot_columns_only(self):
        fields, rows, _ = join_responses(PIVOT, USERS, FEATURES, pivot_prefix='resp_')
        self.assertEqual(fields, ['resp_ID', 'resp_user_id', 'resp_user_confidence', 'resp_email_id',
                                  'user_age', 'stimulus_phishing'])
        self.assertEqual(rows[0]['resp_email_id'], '7')

    def test_prefix_collision_fails(self):
        users = (['user_id', 'user_confidence'], [{'user_id': '1', 'user_confidence': 'x'}, {'user_id': '2', 'user_confidence': 'y'}])
        with self.assertRaises(ValueError):
            join_responses(PIVOT, users, FEATURES, user_prefix='')

    def test_unknown_keys_and_duplicate_pivot_ids_fail(self):
        bad_user = (PIVOT[0], PIVOT[1] + [{'ID': '13', 'user_id': '9', 'user_confidence': '1', 'email_id': '7'}])
        with self.assertRaises(ValueError):
            join_responses(bad_user, USERS, FEATURES)
        bad_email = (PIVOT[0], PIVOT[1] + [{'ID': '13', 'user_id': '1', 'user_confidence': '1', 'email_id': '99'}])
        with self.assertRaises(ValueError):
            join_responses(bad_email, USERS, FEATURES)
        dup_id = (PIVOT[0], PIVOT[1] + [dict(PIVOT[1][0])])
        with self.assertRaises(ValueError):
            join_responses(dup_id, USERS, FEATURES)


if __name__ == '__main__':
    unittest.main()
