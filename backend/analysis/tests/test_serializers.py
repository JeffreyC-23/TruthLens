from django.test import SimpleTestCase

from analysis.serializers import AnalyzeRequestSerializer, AnalyzeUrlRequestSerializer


class AnalyzeRequestSerializerTests(SimpleTestCase):
    def test_rejects_missing_text(self):
        serializer = AnalyzeRequestSerializer(data={})
        self.assertFalse(serializer.is_valid())
        self.assertIn('text', serializer.errors)

    def test_rejects_text_shorter_than_50_characters(self):
        serializer = AnalyzeRequestSerializer(data={'text': 'too short'})
        self.assertFalse(serializer.is_valid())
        self.assertIn('text', serializer.errors)

    def test_accepts_text_of_at_least_50_characters(self):
        serializer = AnalyzeRequestSerializer(data={'text': 'a' * 50})
        self.assertTrue(serializer.is_valid(), serializer.errors)


class AnalyzeUrlRequestSerializerTests(SimpleTestCase):
    def test_adds_https_when_scheme_is_missing(self):
        serializer = AnalyzeUrlRequestSerializer(data={'url': 'example.com/news/article'})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['url'], 'https://example.com/news/article')

    def test_rejects_junk_url(self):
        serializer = AnalyzeUrlRequestSerializer(data={'url': 'http://'})
        self.assertFalse(serializer.is_valid())
        self.assertIn('url', serializer.errors)

    def test_rejects_blank_url(self):
        serializer = AnalyzeUrlRequestSerializer(data={'url': '   '})
        self.assertFalse(serializer.is_valid())
        self.assertIn('url', serializer.errors)
