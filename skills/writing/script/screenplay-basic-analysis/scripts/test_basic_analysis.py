import unittest

from validate_analysis import ROOT, load, validate_analysis


class BasicAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.data = load(ROOT / 'assets' / 'example-basic-analysis.json')

    def test_example_with_explicit_and_inferred_labels(self):
        self.assertEqual(validate_analysis(self.data), [])

    def test_missing_unknown_evidence(self):
        self.data['classificationEvidence'].pop(0)
        self.assertTrue(validate_analysis(self.data))

    def test_evidence_for_different_market(self):
        self.data['market'] = '国内'
        self.assertTrue(validate_analysis(self.data))

    def test_mislabeled_uncertainty(self):
        self.data['classificationEvidence'][0]['basis'] = 'unknown'
        self.assertTrue(validate_analysis(self.data))

    def test_requires_decisions_for_each_classification(self):
        for field, value in [('market', '待确认'), ('audiences', []), ('genres', []),
                             ('audiences', [' — ']), ('genres', ['未知'])]:
            with self.subTest(field=field, value=value):
                data = {**self.data, field: value}
                data['classificationEvidence'] = [row for row in self.data['classificationEvidence']
                                                  if row['field'] != field]
                for label in value if isinstance(value, list) else [value]:
                    data['classificationEvidence'].append(dict(field=field, value=label,
                        basis='inferred', evidence='样稿第一场。'))
                self.assertTrue(validate_analysis(data))

    def test_excludes_production_type(self):
        self.data['productionType'] = '真人'
        self.assertTrue(validate_analysis(self.data))

    def test_excludes_screenplay_payload(self):
        self.data['episodes'] = []
        self.assertTrue(validate_analysis(self.data))


if __name__ == '__main__':
    unittest.main()
