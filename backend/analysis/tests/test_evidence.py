import os
from unittest.mock import patch

import requests
from django.test import SimpleTestCase, override_settings

from analysis.services.evidence_agent import (
    analyze,
    build_evidence_result,
    classify_rating,
    extract_claims,
    find_risky_phrases,
    score_claims,
)
from analysis.services.orchestrator import (
    _aggregate,
    run_analysis,
    run_analysis_frames,
    run_analysis_image,
    run_analysis_video,
    run_analysis_video_text,
)


ARTICLE = 'On March 3, 2024, the CDC said hospitalizations fell by 20 percent.'


def _agent(name, stress=40):
    return {
        'agent': name,
        'label': 'Potentially Misleading',
        'stress_score': stress,
        'confidence': 60,
        'explanation': f'{name} explanation',
        'suspicious_claims': [f'{name} claim'],
        'risky_phrases': [f'{name} phrase'],
        'recommendation': f'{name} recommendation',
    }


def _evidence_result():
    result = _agent('evidence', 55)
    result['sources'] = [{
        'title': 'Hospitalization',
        'url': 'https://en.wikipedia.org/wiki/Hospitalization',
        'publisher': 'Wikipedia',
        'claim': 'hospitalizations fell',
        'verdict': 'unverified',
        'rating': '',
    }]
    return result


class _FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.status_code)

    def json(self):
        return self._payload


def _nasa_lookup(url, params=None, headers=None, timeout=None):
    if params and params.get('prop') == 'extracts':
        return _FakeResponse({
            'query': {
                'pages': {
                    '1': {
                        'extract': (
                            'The Event Horizon Telescope project is an international collaboration. '
                            'The first image of a black hole was published on April 10, 2019.'
                        ),
                    },
                },
            },
        })
    return _FakeResponse({
        'query': {
            'search': [{
                'title': 'Event Horizon Telescope',
                'snippet': 'An international collaboration that studies black holes.',
            }],
        },
    })


def _lookup_response(url, params=None, headers=None, timeout=None):
    if 'factchecktools.googleapis.com' in url:
        return _FakeResponse({
            'claims': [
                {
                    'text': 'Ballot machines flipped the election results overnight.',
                    'claimReview': [{
                        'publisher': {'name': 'Unrelated Desk'},
                        'url': 'https://example.com/unrelated',
                        'title': 'Ballot machines did not flip results',
                        'textualRating': 'False',
                    }],
                },
                {
                    'text': 'The CDC said hospitalizations fell by 20 percent.',
                    'claimReview': [{
                        'publisher': {'name': 'PolitiFact'},
                        'url': 'https://www.politifact.com/factchecks/example/',
                        'title': 'Hospitalizations did not fall by 20 percent',
                        'textualRating': 'False',
                    }],
                },
            ]
        })
    return _FakeResponse({
        'query': {
            'search': [
                {'title': 'Election ballot', 'snippet': 'voting machines and ballots'},
                {
                    'title': 'Hospitalization',
                    'snippet': 'hospitalizations fell during March according to health agencies',
                },
            ]
        }
    })


class ClaimExtractionTests(SimpleTestCase):
    def test_prefers_checkable_sentences_and_caps_at_five(self):
        sentences = [
            f'On day {index}, the agency said infections rose by {index} percent in the city.'
            for index in range(1, 8)
        ]
        claims = extract_claims(' '.join(sentences))
        self.assertEqual(len(claims), 5)
        self.assertIn('said', claims[0])
        self.assertIn('1', claims[0])

    def test_risky_phrases_follow_appearance_order(self):
        phrases = find_risky_phrases(
            'A shocking rumor has it that sources say the report is settled.'
        )
        self.assertEqual(phrases, ['shocking', 'rumor has it', 'sources say'])


class RatingAndScoreTests(SimpleTestCase):
    def test_classify_rating(self):
        self.assertEqual(classify_rating('False'), 'contradicted')
        self.assertEqual(classify_rating('Pants on Fire'), 'contradicted')
        self.assertEqual(classify_rating('Half True'), 'contradicted')
        self.assertEqual(classify_rating('Mostly False'), 'contradicted')
        self.assertEqual(classify_rating('Not true'), 'contradicted')
        self.assertEqual(classify_rating('Mostly True'), 'supported')
        self.assertEqual(classify_rating('True'), 'supported')
        self.assertEqual(classify_rating('Unproven'), 'unverified')
        self.assertEqual(classify_rating(''), 'unverified')

    def test_all_contradicted_is_likely_false(self):
        stress, confidence, label = score_claims(['contradicted', 'contradicted', 'contradicted'])
        self.assertEqual((stress, confidence, label), (95, 90, 'Likely False'))

    def test_all_supported_is_reliable(self):
        stress, confidence, label = score_claims(['supported', 'supported', 'supported'])
        self.assertEqual((stress, confidence, label), (15, 90, 'Reliable'))

    def test_all_unverified_stays_uncertain(self):
        stress, confidence, label = score_claims(['unverified', 'unverified'])
        self.assertEqual((stress, confidence, label), (55, 30, 'Potentially Misleading'))

    def test_loaded_language_nudges_an_unverified_score_without_calling_it_false(self):
        result = build_evidence_result(
            [{'claim': 'A long claim that nobody has reviewed yet today.', 'verdict': 'unverified', 'sources': []}],
            ['shocking'],
        )
        self.assertEqual(result['stress_score'], 58)
        self.assertEqual(result['label'], 'Potentially Misleading')
        self.assertFalse(result['counts_toward_score'])
        self.assertEqual(result['agent'], 'evidence')
        self.assertIn('did not match a published fact-check', result['explanation'])
        self.assertIn('no matching fact-check', result['suspicious_claims'][0])

    def test_contradicted_claim_keeps_its_source(self):
        result = build_evidence_result([{
            'claim': 'Hospitalizations fell by 20 percent.',
            'verdict': 'contradicted',
            'sources': [{
                'title': 'Hospitalizations did not fall',
                'url': 'https://www.politifact.com/factchecks/example/',
                'publisher': 'PolitiFact',
                'verdict': 'contradicted',
                'rating': 'False',
            }],
        }])
        self.assertEqual(result['label'], 'Likely False')
        self.assertTrue(result['counts_toward_score'])
        self.assertIn('PolitiFact', result['suspicious_claims'][0])
        self.assertEqual(result['sources'][0]['url'], 'https://www.politifact.com/factchecks/example/')
        self.assertEqual(result['recommendation'], 'Read the linked fact-checks before sharing this article.')


class EvidenceLookupTests(SimpleTestCase):
    @override_settings(FACT_CHECK_API_KEY='test-key')
    @patch('analysis.services.evidence_agent.requests.get', side_effect=_lookup_response)
    def test_analyze_uses_related_fact_check_and_wikipedia(self, mock_get):
        result = analyze(ARTICLE)
        self.assertEqual(result['agent'], 'evidence')
        self.assertEqual(result['label'], 'Likely False')
        urls = [source['url'] for source in result['sources']]
        self.assertIn('https://www.politifact.com/factchecks/example/', urls)
        self.assertNotIn('https://example.com/unrelated', urls)
        self.assertTrue(any('wikipedia.org' in url for url in urls))
        self.assertTrue(any('factchecktools' in call.args[0] for call in mock_get.call_args_list))
        fact_params = next(
            call.kwargs['params'] for call in mock_get.call_args_list
            if 'factchecktools' in call.args[0]
        )
        self.assertEqual(fact_params['key'], 'test-key')

    @override_settings(FACT_CHECK_API_KEY='')
    @patch('analysis.services.evidence_agent.requests.get', side_effect=_nasa_lookup)
    def test_wikipedia_article_that_states_the_facts_is_reliable(self, _mock_get):
        result = analyze(
            'In 2019, NASA captured the first-ever image of a black hole through an '
            'international collaboration known as the Event Horizon Telescope.'
        )
        self.assertEqual(result['label'], 'Reliable')
        self.assertLessEqual(result['stress_score'], 30)
        self.assertEqual(result['sources'][0]['verdict'], 'supported')
        self.assertEqual(result['sources'][0]['publisher'], 'Wikipedia')
        self.assertIn('Wikipedia agrees with the main facts', result['explanation'])
        self.assertNotIn('no matching fact-check', ' '.join(result['suspicious_claims']))

    @override_settings(FACT_CHECK_API_KEY='')
    @patch('analysis.services.evidence_agent.requests.get', side_effect=_nasa_lookup)
    def test_a_hoax_wording_is_not_treated_as_supported(self, _mock_get):
        result = analyze(
            'In 2019, the Event Horizon Telescope international collaboration published a hoax black hole image.'
        )
        self.assertNotEqual(result['label'], 'Reliable')
        self.assertNotEqual(result['sources'][0]['verdict'], 'supported')

    @override_settings(FACT_CHECK_API_KEY='')
    @patch('analysis.services.evidence_agent.requests.get', side_effect=_lookup_response)
    def test_missing_fact_check_key_skips_that_api(self, mock_get):
        result = analyze(ARTICLE)
        urls = [call.args[0] for call in mock_get.call_args_list]
        self.assertTrue(urls)
        self.assertTrue(all('wikipedia.org' in url for url in urls))
        self.assertTrue(result['suspicious_claims'])
        self.assertNotEqual(result['label'], 'Likely False')

    @override_settings(FACT_CHECK_API_KEY='test-key')
    @patch('analysis.services.evidence_agent.requests.get', side_effect=requests.Timeout('slow'))
    def test_lookup_errors_still_return_a_verdict(self, _mock_get):
        result = analyze(ARTICLE)
        self.assertEqual(result['agent'], 'evidence')
        self.assertEqual(result['sources'], [])
        self.assertIn('no matching fact-check', result['suspicious_claims'][0])


class EvidenceOrchestratorTests(SimpleTestCase):
    @override_settings(OPENAI_API_KEY='', GEMINI_API_KEY='', ANTHROPIC_API_KEY='')
    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze')
    @patch('analysis.services.orchestrator.gemini_analyze')
    @patch('analysis.services.orchestrator.gpt_analyze')
    def test_no_commercial_keys_runs_evidence_only(self, gpt, gemini, claude, evidence):
        evidence.return_value = _evidence_result()
        result = run_analysis(ARTICLE)
        gpt.assert_not_called()
        gemini.assert_not_called()
        claude.assert_not_called()
        evidence.assert_called_once_with(ARTICLE)
        self.assertEqual([row['agent'] for row in result['individual']], ['evidence'])
        self.assertTrue(result['free_check_only'])
        self.assertTrue(result['consensus']['free_check_only'])
        self.assertEqual(result['consensus']['agents'], ['evidence'])
        self.assertEqual(
            result['consensus']['sources'][0]['url'],
            'https://en.wikipedia.org/wiki/Hospitalization',
        )

    @override_settings(OPENAI_API_KEY='openai', GEMINI_API_KEY='gemini', ANTHROPIC_API_KEY='anthropic')
    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze')
    @patch('analysis.services.orchestrator.gemini_analyze')
    @patch('analysis.services.orchestrator.gpt_analyze')
    def test_configured_keys_run_evidence_beside_commercial_models(
        self, gpt, gemini, claude, evidence
    ):
        gpt.return_value = _agent('gpt', 20)
        gemini.return_value = _agent('gemini', 30)
        claude.return_value = _agent('claude', 40)
        hit = _evidence_result()
        hit['counts_toward_score'] = True
        hit['stress_score'] = 95
        evidence.return_value = hit
        result = run_analysis(ARTICLE)
        gpt.assert_called_once()
        gemini.assert_called_once()
        claude.assert_called_once()
        evidence.assert_called_once()
        self.assertFalse(result['free_check_only'])
        self.assertEqual(len(result['individual']), 4)
        self.assertIn('evidence', [row['agent'] for row in result['individual']])
        self.assertEqual(result['consensus']['stress_score'], 30)
        self.assertEqual(result['consensus']['sources'], [])
        evidence_card = next(row for row in result['individual'] if row['agent'] == 'evidence')
        self.assertEqual(
            evidence_card['sources'][0]['url'],
            'https://en.wikipedia.org/wiki/Hospitalization',
        )

    @override_settings(OPENAI_API_KEY='openai', GEMINI_API_KEY='gemini', ANTHROPIC_API_KEY='anthropic')
    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze', return_value=_agent('claude', 40))
    @patch('analysis.services.orchestrator.gemini_analyze', return_value=_agent('gemini', 30))
    @patch('analysis.services.orchestrator.gpt_analyze', return_value=_agent('gpt', 20))
    def test_video_text_path_skips_evidence(self, gpt, gemini, claude, evidence):
        result = run_analysis(ARTICLE, include_evidence=False)
        evidence.assert_not_called()
        gpt.assert_called_once()
        gemini.assert_called_once()
        claude.assert_called_once()
        self.assertFalse(result['free_check_only'])

    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze_image', return_value=_agent('claude', 40))
    @patch('analysis.services.orchestrator.gemini_analyze_image', return_value=_agent('gemini', 30))
    @patch('analysis.services.orchestrator.gpt_analyze_image', return_value=_agent('gpt', 20))
    def test_image_analysis_checks_extracted_claims(self, gpt, gemini, claude, evidence):
        gpt.return_value = _agent('gpt', 82)
        gpt.return_value['suspicious_claims'] = [
            'San Jose State University has a 56.9 percent dropout rate within four years.'
        ]
        gemini.return_value = _agent('gemini', 88)
        claude.return_value = _agent('claude', 84)
        hit = _evidence_result()
        hit['counts_toward_score'] = True
        hit['stress_score'] = 15
        evidence.return_value = hit
        result = run_analysis_image('abc', 'image/png')
        evidence.assert_called_once()
        looked_up = evidence.call_args.args[0]
        self.assertIn('56.9 percent dropout rate', looked_up)
        self.assertIn('evidence', [row['agent'] for row in result['individual']])
        self.assertEqual(result['consensus']['stress_score'], round((82 + 88 + 84) / 3))
        self.assertEqual(result['consensus']['label'], 'Likely False')
        gpt.assert_called_once()
        gemini.assert_called_once()
        claude.assert_called_once()

    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze_image', return_value=_agent('claude', 84))
    @patch('analysis.services.orchestrator.gemini_analyze_image', return_value=_agent('gemini', 88))
    @patch('analysis.services.orchestrator.gpt_analyze_image', return_value=_agent('gpt', 82))
    def test_image_keeps_a_fact_check_miss_beside_the_models(self, gpt, gemini, claude, evidence):
        for agent, name in ((gpt, 'gpt'), (gemini, 'gemini'), (claude, 'claude')):
            agent.return_value['suspicious_claims'] = [
                'San Jose State University has a 56.9 percent dropout rate within four years.'
            ]
            agent.return_value['agent'] = name
        miss = _evidence_result()
        miss['sources'] = [{
            'title': 'San Jose State University',
            'url': 'https://en.wikipedia.org/wiki/San_Jose_State_University',
            'publisher': 'Wikipedia',
            'verdict': 'unverified',
        }]
        evidence.return_value = miss
        result = run_analysis_image('abc', 'image/png')
        self.assertIn('evidence', [row['agent'] for row in result['individual']])
        self.assertEqual(result['consensus']['stress_score'], round((82 + 88 + 84) / 3))
        self.assertEqual(result['consensus']['sources'], [])
        card = next(row for row in result['individual'] if row['agent'] == 'evidence')
        self.assertEqual(card['sources'][0]['publisher'], 'Wikipedia')

    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze_image', return_value=_agent('claude', 40))
    @patch('analysis.services.orchestrator.gemini_analyze_image', return_value=_agent('gemini', 30))
    @patch('analysis.services.orchestrator.gpt_analyze_image', return_value=_agent('gpt', 20))
    def test_image_with_no_checkable_claims_still_shows_free_check(self, gpt, gemini, claude, evidence):
        for agent in (gpt, gemini, claude):
            agent.return_value['suspicious_claims'] = ['short']
        result = run_analysis_image('abc', 'image/png')
        evidence.assert_not_called()
        gpt.assert_called_once()
        gemini.assert_called_once()
        claude.assert_called_once()
        card = next(row for row in result['individual'] if row['agent'] == 'evidence')
        self.assertIn('No checkable claims', card['explanation'])
        self.assertFalse(card['counts_toward_score'])
        self.assertEqual(result['consensus']['stress_score'], round((20 + 30 + 40) / 3))

    def test_aggregate_drops_non_http_sources(self):
        gpt = _agent('gpt', 20)
        gpt['sources'] = [
            {'title': 'bad', 'url': 'javascript:alert(1)', 'publisher': 'nope'},
            {'title': 'Desk', 'url': 'https://example.com/check', 'publisher': 'Desk'},
        ]
        evidence = _evidence_result()
        evidence['counts_toward_score'] = True
        aggregated = _aggregate([gpt, evidence])
        self.assertEqual(
            [source['url'] for source in aggregated['consensus']['sources']],
            ['https://example.com/check'],
        )


class VideoEvidenceTests(SimpleTestCase):
    @override_settings(OPENAI_API_KEY='openai', GEMINI_API_KEY='gemini', ANTHROPIC_API_KEY='anthropic')
    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze_video', return_value=_agent('claude', 68))
    @patch('analysis.services.orchestrator.gemini_analyze_video', return_value=_agent('gemini', 40))
    @patch('analysis.services.orchestrator.gpt_analyze_video', return_value=_agent('gpt', 65))
    def test_video_keeps_a_miss_without_changing_the_score(self, gpt, gemini, claude, evidence):
        evidence.return_value = _evidence_result()
        frames = [('abc', 'image/jpeg')]
        model_score = round((65 + 40 + 68) / 3)
        missed = run_analysis_video('The hearing notes were read aloud. ' * 3, frames)
        evidence.assert_called_once()
        self.assertIn('evidence', [row['agent'] for row in missed['individual']])
        self.assertEqual(missed['consensus']['stress_score'], model_score)

        hit = _evidence_result()
        hit['counts_toward_score'] = True
        hit['stress_score'] = 15
        hit['label'] = 'Reliable'
        evidence.return_value = hit
        found = run_analysis_video('The hearing notes were read aloud. ' * 3, frames)
        self.assertIn('evidence', [row['agent'] for row in found['individual']])
        self.assertEqual(found['consensus']['stress_score'], model_score)
        gpt.assert_called()
        gemini.assert_called()
        claude.assert_called()

    @override_settings(OPENAI_API_KEY='openai', GEMINI_API_KEY='gemini', ANTHROPIC_API_KEY='anthropic')
    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze', return_value=_agent('claude', 30))
    @patch('analysis.services.orchestrator.gemini_analyze', return_value=_agent('gemini', 30))
    @patch('analysis.services.orchestrator.gpt_analyze', return_value=_agent('gpt', 20))
    def test_caption_only_video_keeps_a_miss_out_of_the_score(self, gpt, gemini, claude, evidence):
        evidence.return_value = _evidence_result()
        result = run_analysis_video_text(ARTICLE)
        evidence.assert_called_once_with(ARTICLE)
        self.assertIn('evidence', [row['agent'] for row in result['individual']])
        self.assertEqual(result['consensus']['stress_score'], round((20 + 30 + 30) / 3))
        gpt.assert_called_once()
        gemini.assert_called_once()
        claude.assert_called_once()

    @patch.dict(os.environ, {'TRUTHLENS_MOCK_MODE': '0'})
    @patch('analysis.services.orchestrator.evidence_analyze')
    @patch('analysis.services.orchestrator.claude_analyze_frames')
    @patch('analysis.services.orchestrator.gemini_analyze_frames')
    @patch('analysis.services.orchestrator.gpt_analyze_frames')
    def test_frames_keep_the_free_check_out_of_the_score(self, gpt, gemini, claude, evidence):
        claim = 'San Jose State University has a 56.9 percent dropout rate within four years.'
        for agent, name, stress in ((gpt, 'gpt', 20), (gemini, 'gemini', 30), (claude, 'claude', 40)):
            row = _agent(name, stress)
            row['suspicious_claims'] = [claim]
            agent.return_value = row
        hit = _evidence_result()
        hit['counts_toward_score'] = True
        hit['stress_score'] = 95
        evidence.return_value = hit
        result = run_analysis_frames([('abc', 'image/jpeg')])
        evidence.assert_called_once()
        self.assertIn(claim, evidence.call_args.args[0])
        self.assertIn('evidence', [row['agent'] for row in result['individual']])
        self.assertEqual(result['consensus']['stress_score'], round((20 + 30 + 40) / 3))
