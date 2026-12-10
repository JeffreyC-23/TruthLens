import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings

from analysis.media_views import local_media_file


class LocalMediaTests(TestCase):
    def test_upload_is_hidden_outside_desktop_mode(self):
        upload = SimpleUploadedFile('shot.png', b'\x89PNG\r\n', content_type='image/png')
        response = self.client.post('/api/media/', {'image': upload})
        self.assertEqual(response.status_code, 404)

    def test_desktop_round_trip_serves_the_saved_file(self):
        png = b'\x89PNG\r\n\x1a\n'
        with tempfile.TemporaryDirectory() as directory:
            with override_settings(DESKTOP_MODE=True, ANALYSIS_MEDIA_ROOT=directory):
                upload = SimpleUploadedFile('shot.png', png, content_type='image/png')
                saved = self.client.post('/api/media/', {'image': upload})
                self.assertEqual(saved.status_code, 200)
                image_path = saved.json()['image_path']
                self.assertTrue(image_path.startswith('local/'))
                name = image_path.split('/', 1)[1]
                self.assertEqual(Path(directory, name).read_bytes(), png)

                fetched = self.client.get(f'/api/media/{name}/')
                self.assertEqual(fetched.status_code, 200)
                self.assertEqual(b''.join(fetched.streaming_content), png)
                self.assertEqual(fetched['Content-Type'], 'image/png')

                missing = self.client.get('/api/media/not-a-real-file.png/')
                self.assertEqual(missing.status_code, 404)
                escaped = self.client.get(f'/api/media/{"a" * 32}.png/')
                self.assertEqual(escaped.status_code, 404)
                traversal = local_media_file(RequestFactory().get('/'), '../secret.png')
                self.assertEqual(traversal.status_code, 404)

    def test_desktop_rejects_a_non_image(self):
        with tempfile.TemporaryDirectory() as directory:
            with override_settings(DESKTOP_MODE=True, ANALYSIS_MEDIA_ROOT=directory):
                upload = SimpleUploadedFile('notes.txt', b'hello', content_type='text/plain')
                response = self.client.post('/api/media/', {'image': upload})
                self.assertEqual(response.status_code, 400)
