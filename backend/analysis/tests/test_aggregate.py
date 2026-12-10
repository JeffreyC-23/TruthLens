from django.test import SimpleTestCase

from analysis.services.orchestrator import _aggregate


def _sourced(stress, agent):
    row = _result(stress, agent=agent)
    row['label'] = 'Likely False'
    row['sources'] = [{
        'title': 'Check',
        'url': 'https://example.com/check',
        'publisher': 'Desk',
    }]
    return row


def _result(stress, confidence=80, claims=None, phrases=None, recommendation='rec', agent='gpt'):
    return {
        'agent': agent,
        'label': 'Reliable',
        'stress_score': stress,
        'confidence': confidence,
        'explanation': f'{agent} explanation',
        'suspicious_claims': claims or [],
        'risky_phrases': phrases or [],
        'recommendation': recommendation,
    }


class AggregatePassthroughTest(SimpleTestCase):
    def test_single_agent_mirrors_result(self):
        r = _result(25)
        out = _aggregate([r])
        self.assertEqual(out['consensus']['label'], r['label'])
        self.assertEqual(out['consensus']['stress_score'], r['stress_score'])
        self.assertEqual(out['individual'], [r])


class AggregateLabelThresholdTest(SimpleTestCase):
    def test_stress_30_is_reliable(self):
        out = _aggregate([_result(30, agent='a'), _result(30, agent='b')])
        self.assertEqual(out['consensus']['label'], 'Reliable')

    def test_stress_31_is_potentially_misleading(self):
        out = _aggregate([_result(31, agent='a'), _result(31, agent='b')])
        self.assertEqual(out['consensus']['label'], 'Potentially Misleading')

    def test_stress_70_is_potentially_misleading(self):
        out = _aggregate([_result(70, agent='a'), _result(70, agent='b')])
        self.assertEqual(out['consensus']['label'], 'Potentially Misleading')

    def test_stress_71_is_likely_false(self):
        out = _aggregate([_sourced(71, 'a'), _sourced(71, 'b')])
        self.assertEqual(out['consensus']['label'], 'Likely False')
        self.assertEqual(out['consensus']['stress_score'], 71)


class AggregateDeduplicationTest(SimpleTestCase):
    def test_duplicate_claims_collapsed(self):
        r1 = _result(50, claims=['claim A', 'claim B'], agent='a')
        r2 = _result(50, claims=['claim A', 'claim C'], agent='b')
        out = _aggregate([r1, r2])
        claims = out['consensus']['suspicious_claims']
        self.assertEqual(claims.count('claim A'), 1)
        self.assertIn('claim B', claims)
        self.assertIn('claim C', claims)

    def test_duplicate_phrases_collapsed(self):
        r1 = _result(50, phrases=['p1', 'p2'], agent='a')
        r2 = _result(50, phrases=['p1', 'p3'], agent='b')
        out = _aggregate([r1, r2])
        phrases = out['consensus']['risky_phrases']
        self.assertEqual(phrases.count('p1'), 1)


class AggregateCapTest(SimpleTestCase):
    def test_claims_capped_at_5(self):
        claims = [f'claim {i}' for i in range(6)]
        r1 = _result(50, claims=claims[:3], agent='a')
        r2 = _result(50, claims=claims[3:], agent='b')
        out = _aggregate([r1, r2])
        self.assertLessEqual(len(out['consensus']['suspicious_claims']), 5)

    def test_phrases_capped_at_8(self):
        phrases = [f'phrase {i}' for i in range(9)]
        r1 = _result(50, phrases=phrases[:5], agent='a')
        r2 = _result(50, phrases=phrases[5:], agent='b')
        out = _aggregate([r1, r2])
        self.assertLessEqual(len(out['consensus']['risky_phrases']), 8)


class AggregateUnsourcedCapTest(SimpleTestCase):
    def test_unsourced_outlier_cannot_force_likely_false(self):
        gemini = _result(95, agent='gemini')
        gemini['label'] = 'Likely False'
        out = _aggregate([
            _result(65, agent='gpt'),
            _result(68, agent='claude'),
            gemini,
        ])
        saved = next(row for row in out['individual'] if row['agent'] == 'gemini')
        self.assertEqual(saved['stress_score'], 70)
        self.assertEqual(saved['label'], 'Potentially Misleading')
        self.assertLessEqual(out['consensus']['stress_score'], 70)
        self.assertNotEqual(out['consensus']['label'], 'Likely False')

    def test_sourced_high_score_stays_likely_false(self):
        out = _aggregate([_sourced(95, 'gemini')])
        self.assertEqual(out['individual'][0]['stress_score'], 95)
        self.assertEqual(out['consensus']['label'], 'Likely False')

    def test_single_unsourced_high_score_is_capped(self):
        row = _result(95, agent='gemini')
        row['label'] = 'Likely False'
        out = _aggregate([row])
        self.assertEqual(out['consensus']['stress_score'], 70)
        self.assertEqual(out['consensus']['label'], 'Potentially Misleading')

    def test_evidence_score_is_left_out_of_the_model_average(self):
        evidence = _result(95, agent='evidence')
        evidence['counts_toward_score'] = True
        evidence['label'] = 'Likely False'
        out = _aggregate([
            _result(40, agent='gpt'),
            _result(50, agent='gemini'),
            _result(60, agent='claude'),
            evidence,
        ])
        self.assertEqual(len(out['individual']), 4)
        self.assertEqual(out['consensus']['stress_score'], 50)
        self.assertEqual(out['consensus']['label'], 'Potentially Misleading')
        self.assertNotIn('EVIDENCE', out['consensus']['explanation'])

    def test_unsourced_image_score_is_kept(self):
        row = _result(85, agent='gemini')
        row['label'] = 'Likely False'
        out = _aggregate([row], cap_unsourced=False)
        self.assertEqual(out['consensus']['stress_score'], 85)
        self.assertEqual(out['consensus']['label'], 'Likely False')


class AggregateRecommendationTest(SimpleTestCase):
    def test_most_stressed_agent_recommendation_chosen(self):
        r1 = _result(40, recommendation='calm rec', agent='a')
        r2 = _result(80, recommendation='urgent rec', agent='b')
        out = _aggregate([r1, r2])
        self.assertEqual(out['consensus']['recommendation'], 'urgent rec')
