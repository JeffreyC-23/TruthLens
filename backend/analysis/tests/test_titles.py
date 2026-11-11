from django.test import SimpleTestCase

from analysis.services.titles import descriptive_title
from analysis.services.url_fetch import page_headline


class PageHeadlineTests(SimpleTestCase):
    def test_prefers_open_graph_title(self):
        html = """
        <html><head>
          <title>ABC News - Breaking News</title>
          <meta property="og:title" content="Senate passes climate bill" />
        </head></html>
        """
        self.assertEqual(page_headline(html), 'Senate passes climate bill')

    def test_falls_back_to_document_title(self):
        html = '<html><head><title>Campus paper  &amp;  notes</title></head></html>'
        self.assertEqual(page_headline(html), 'Campus paper & notes')


class DescriptiveTitleTests(SimpleTestCase):
    def test_article_prefers_the_claim_over_the_opening_sentence(self):
        title = descriptive_title({
            'input_type': 'article',
            'content': (
                'San José State University faculty said the hiring freeze will last '
                'through the spring semester.'
            ),
            'consensus': {
                'suspicious_claims': [
                    'The memo claims the hiring freeze is permanent, but quotes no dated policy.'
                ],
            },
        })
        self.assertEqual(
            title,
            'The memo claims the hiring freeze is permanent, but quotes no dated policy.',
        )

    def test_url_prefers_the_claim_over_the_headline(self):
        title = descriptive_title({
            'input_type': 'url',
            'input_url': 'https://www.abcnews.com/politics/story',
            'page_title': 'Senate passes climate bill',
            'consensus': {
                'suspicious_claims': [
                    'The story says the bill bans gas cars, but the text only sets a study.'
                ],
            },
        })
        self.assertEqual(
            title,
            'The story says the bill bans gas cars, but the text only sets a study.',
        )

    def test_video_prefers_the_claim_over_the_transcript(self):
        title = descriptive_title({
            'input_type': 'video',
            'content': 'Hey everyone, welcome back to the channel today.',
            'input_url': 'https://www.youtube.com/watch?v=abc',
            'consensus': {
                'suspicious_claims': [
                    'The speaker says the mayor admitted the budget leak, but no clip shows that.'
                ],
            },
        })
        self.assertEqual(
            title,
            'The speaker says the mayor admitted the budget leak, but no clip shows that.',
        )

    def test_article_uses_the_opening_sentence_on_a_word_boundary(self):
        text = (
            'San José State University faculty said the hiring freeze will last '
            'through the spring semester. More details follow in the full memo.'
        )
        title = descriptive_title({'input_type': 'article', 'content': text})
        self.assertTrue(title.startswith('San José State University faculty said'))
        self.assertNotIn('Universi…', title)
        self.assertLessEqual(len(title), 80)

    def test_url_uses_the_page_headline(self):
        title = descriptive_title({
            'input_type': 'url',
            'input_url': 'https://www.abcnews.com/politics/story',
            'page_title': 'Senate passes climate bill',
            'title': 'abcnews.com',
        })
        self.assertEqual(title, 'Senate passes climate bill')

    def test_url_without_a_headline_uses_the_hostname(self):
        title = descriptive_title({
            'input_type': 'url',
            'input_url': 'https://www.abcnews.com/politics/story',
        })
        self.assertEqual(title, 'abcnews.com')

    def test_photo_uses_the_claim_instead_of_a_generic_label(self):
        title = descriptive_title({
            'input_type': 'image',
            'content': 'IMG_2044.jpg',
            'title': 'Photo analysis',
            'consensus': {
                'explanation': '[CLAUDE] The screenshot repeats an unsourced claim.',
                'suspicious_claims': [
                    'The flyer says tuition will double next semester, but no document is cited.'
                ],
            },
        })
        self.assertEqual(
            title,
            'The flyer says tuition will double next semester, but no document is cited.',
        )

    def test_photo_uses_a_real_filename_when_the_verdict_is_empty(self):
        title = descriptive_title({
            'input_type': 'image',
            'content': 'campus-protest-flyer.png',
            'consensus': {'explanation': 'ok', 'suspicious_claims': []},
        })
        self.assertEqual(title, 'campus protest flyer')

    def test_video_uses_the_transcript_when_the_verdict_has_no_subject(self):
        title = descriptive_title({
            'input_type': 'video',
            'content': 'The mayor denied the budget leak in a hallway interview. Then the clip cuts away.',
            'input_url': 'https://www.youtube.com/watch?v=abc',
        })
        self.assertEqual(title, 'The mayor denied the budget leak in a hallway interview.')
