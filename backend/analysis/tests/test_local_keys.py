import os
from pathlib import Path

import pytest
from django.conf import settings
from django.test import override_settings

from analysis.services import local_keys


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    backend = tmp_path / 'backend'
    backend.mkdir()
    path = backend / '.env'
    monkeypatch.setattr(settings, 'BASE_DIR', backend)
    return path


def test_save_keys_writes_env_and_runtime(env_file):
    status = local_keys.save_keys({
        'OPENAI_API_KEY': 'sk-test-openai-key-123456',
        'GEMINI_API_KEY': 'gemini-test-key-123456',
        'ANTHROPIC_API_KEY': 'sk-ant-test-key-123456',
    })
    assert status['all_configured'] is True
    text = env_file.read_text(encoding='utf-8')
    assert 'OPENAI_API_KEY=sk-test-openai-key-123456' in text
    assert os.environ['OPENAI_API_KEY'] == 'sk-test-openai-key-123456'
    assert settings.OPENAI_API_KEY == 'sk-test-openai-key-123456'
    assert '…' in status['keys']['OPENAI_API_KEY']['masked']


def test_save_keys_ignores_masked_placeholder(env_file):
    local_keys.save_keys({'OPENAI_API_KEY': 'sk-real-key-abcdefgh'})
    local_keys.save_keys({'OPENAI_API_KEY': 'sk-r…efgh'})
    assert os.environ['OPENAI_API_KEY'] == 'sk-real-key-abcdefgh'


@override_settings(DESKTOP_MODE=True, DESKTOP_USER_ID='11111111-1111-1111-1111-111111111111')
def test_settings_status_endpoint(client):
    response = client.get('/api/settings/status/')
    assert response.status_code == 200
    body = response.json()
    assert body['desktop'] is True
    assert 'keys' in body
    assert 'display_name' in body
    assert 'credits' in body


def test_save_display_name_and_credits(env_file):
    status = local_keys.save_keys({
        'display_name': 'Jeffrey',
        'credits': {'openai': '10', 'gemini': '5.5', 'claude': ''},
    })
    assert status['display_name'] == 'Jeffrey'
    assert status['credits']['openai'] == '10.00'
    assert status['credits']['gemini'] == '5.50'
    text = env_file.read_text(encoding='utf-8')
    assert 'DESKTOP_DISPLAY_NAME=Jeffrey' in text


@pytest.mark.django_db
def test_settings_spend_endpoint(client):
    response = client.get('/api/settings/spend/')
    assert response.status_code == 200
    body = response.json()
    assert 'total_spent_usd' in body
    assert 'providers' in body
    assert len(body['providers']) == 3
