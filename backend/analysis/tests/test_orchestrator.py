from django.test import SimpleTestCase

from analysis.services.orchestrator import _aggregate


def _agent_result(agent, stress_score, label, confidence=70, extra_claims=None, extra_phrases=None):
    return {
        'agent': agent,
        'label': label,
        'stress_score': stress_score,
        'confidence': confidence,
        'explanation': f'{agent} explanation',
        'suspicious_claims': extra_claims or [f'{agent} claim'],
        'risky_phrases': extra_phrases or [f'{agent} phrase'],
        'recommendation': f'{agent} recommendation',
    }


class AggregateTests(SimpleTestCase):
    def test_single_result_is_wrapped_without_relabeling(self):
        result = _agent_result('gpt', 90, 'Likely False')
        result['sources'] = [{
            'title': 'Check',
            'url': 'https://example.com/check',
            'publisher': 'Desk',
        }]
        aggregated = _aggregate([result])
        self.assertEqual(aggregated['individual'], [result])
        self.assertEqual(aggregated['consensus']['stress_score'], 90)
        self.assertEqual(aggregated['consensus']['label'], 'Likely False')
        self.assertEqual(aggregated['consensus']['explanation'], 'gpt explanation')

    def test_averages_stress_score_and_derives_label(self):
        aggregated = _aggregate([
            _agent_result('gpt', 10, 'Reliable'),
            _agent_result('gemini', 20, 'Reliable'),
            _agent_result('claude', 30, 'Reliable'),
        ])
        consensus = aggregated['consensus']
        self.assertEqual(consensus['stress_score'], 20)
        self.assertEqual(consensus['confidence'], 70)
        self.assertEqual(consensus['label'], 'Reliable')
        self.assertEqual(len(aggregated['individual']), 3)

    def test_mid_range_average_is_potentially_misleading(self):
        aggregated = _aggregate([
            _agent_result('gpt', 40, 'Potentially Misleading'),
            _agent_result('claude', 60, 'Potentially Misleading'),
        ])
        self.assertEqual(aggregated['consensus']['stress_score'], 50)
        self.assertEqual(aggregated['consensus']['label'], 'Potentially Misleading')

    def test_high_average_is_likely_false(self):
        gpt = _agent_result('gpt', 80, 'Likely False')
        claude = _agent_result('claude', 90, 'Likely False')
        for row in (gpt, claude):
            row['sources'] = [{
                'title': 'Check',
                'url': 'https://example.com/check',
                'publisher': 'Desk',
            }]
        aggregated = _aggregate([gpt, claude])
        self.assertEqual(aggregated['consensus']['stress_score'], 85)
        self.assertEqual(aggregated['consensus']['label'], 'Likely False')
        self.assertEqual(aggregated['consensus']['recommendation'], 'claude recommendation')
