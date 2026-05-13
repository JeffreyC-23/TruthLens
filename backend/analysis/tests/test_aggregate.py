from django.test import SimpleTestCase

from analysis.services.orchestrator import _aggregate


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
        out = _aggregate([_result(71, agent='a'), _result(71, agent='b')])
        self.assertEqual(out['consensus']['label'], 'Likely False')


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


class AggregateRecommendationTest(SimpleTestCase):
    def test_most_stressed_agent_recommendation_chosen(self):
        r1 = _result(40, recommendation='calm rec', agent='a')
        r2 = _result(80, recommendation='urgent rec', agent='b')
        out = _aggregate([r1, r2])
        self.assertEqual(out['consensus']['recommendation'], 'urgent rec')
