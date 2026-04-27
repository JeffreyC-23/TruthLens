from django.test import SimpleTestCase

from analysis.serializers import AnalyzeRequestSerializer, AnalyzeUrlRequestSerializer


class AnalyzeRequestSerializerTest(SimpleTestCase):
    def _valid(self, text):
        s = AnalyzeRequestSerializer(data={'text': text})
        self.assertTrue(s.is_valid(), s.errors)

    def _invalid(self, text):
        s = AnalyzeRequestSerializer(data={'text': text})
        self.assertFalse(s.is_valid())

    def test_49_chars_rejected(self):
        self._invalid('a' * 49)

    def test_50_chars_accepted(self):
        self._valid('a' * 50)

    def test_50000_chars_accepted(self):
        self._valid('a' * 50000)

    def test_50001_chars_rejected(self):
        self._invalid('a' * 50001)

    def test_missing_field_rejected(self):
        s = AnalyzeRequestSerializer(data={})
        self.assertFalse(s.is_valid())
        self.assertIn('text', s.errors)

    def test_blank_string_rejected(self):
        self._invalid('')


class AnalyzeUrlRequestSerializerTest(SimpleTestCase):
    def _validate(self, url):
        s = AnalyzeUrlRequestSerializer(data={'url': url})
        s.is_valid()
        return s

    def test_bare_domain_normalized_to_https(self):
        s = self._validate('example.com')
        self.assertTrue(s.is_valid(), s.errors)
        self.assertEqual(s.validated_data['url'], 'https://example.com')

    def test_https_url_passes_through(self):
        s = self._validate('https://example.com/article')
        self.assertTrue(s.is_valid(), s.errors)
        self.assertEqual(s.validated_data['url'], 'https://example.com/article')

    def test_ftp_scheme_rejected(self):
        s = self._validate('ftp://example.com')
        self.assertFalse(s.is_valid())

    def test_empty_string_rejected(self):
        s = self._validate('')
        self.assertFalse(s.is_valid())

    def test_missing_field_rejected(self):
        s = AnalyzeUrlRequestSerializer(data={})
        self.assertFalse(s.is_valid())
        self.assertIn('url', s.errors)

    def test_http_url_accepted(self):
        s = self._validate('http://example.com/article')
        self.assertTrue(s.is_valid(), s.errors)
        self.assertEqual(s.validated_data['url'], 'http://example.com/article')
