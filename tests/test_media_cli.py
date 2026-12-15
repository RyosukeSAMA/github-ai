"""Run real CLI commands against local fixtures, with no paid network traffic."""
import base64
import json
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from pantheon.cli import app
from pantheon.core.media import MediaService


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('PANTHEON_WORKSPACE', str(tmp_path))
    monkeypatch.setenv('PANTHEON_STATE_MODE', 'workspace')
    monkeypatch.setenv('PANTHEON_DATA_DIR', str(tmp_path / 'data'))
    monkeypatch.setenv('PANTHEON_MODEL_DOCS_SYNC', '0')
    (tmp_path / 'config').mkdir()
    (tmp_path / 'config/pantheon.yaml').write_text(
        'pantheon:\n  roles: {}\nprovider_connections:\n'
        '  gemini: {api_key: fake-google-secret}\n  openai: {api_key: fake-openai-secret}\n'
        '  anthropic: {enabled: false}\n'
    )
    (tmp_path / 'file.pdf').write_bytes(b'%PDF-1.7\nsample\n')
    (tmp_path / 'sound.wav').write_bytes(b'RIFF0000WAVEdata')
    calls = []

    def respond(self, request):
        calls.append(request.url.path)
        if request.url.path.endswith(':generateContent'):
            assert json.loads(request.content)['contents'][0]['parts'][0]['text'] == 'A garden'
            png = base64.b64encode(b'\x89PNG\r\n\x1a\nimage').decode()
            return httpx.Response(200, json={'candidates': [{'content': {'parts': [
                {'inlineData': {'mimeType': 'image/png', 'data': png}}]}}]})
        if request.url.path.endswith('/interactions'):
            return httpx.Response(200, json={'status': 'completed', 'steps': [
                {'type': 'model_output', 'content': [{'type': 'text', 'text': 'The PDF summary.'}]}]})
        if request.url.path.endswith('/audio/transcriptions'):
            return httpx.Response(200, json={'text': 'Sample audio transcript.'})
        pytest.fail('Unexpected HTTP request')

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', respond)
    return calls


def run(*args, answer='', code=0):
    result = CliRunner().invoke(app, ['media', *args], input=answer, terminal_width=160)
    assert result.exit_code == code, (result.output, result.exception)
    assert 'fake-google-secret' not in result.output and 'fake-openai-secret' not in result.output
    return result.output


def test_model_ids_are_readable_in_standard_terminal(workspace, monkeypatch):
    monkeypatch.setenv('COLUMNS', '80')
    assert 'gpt-image-2.6-flare' in run('status')
    assert not workspace


def test_status_setup_and_json_compatibility(workspace):
    before = json.loads(run())
    assert json.loads(run('status', '--json')) == before
    assert 'Cancelled' in run('setup', 'audio', answer='my-transcriber\nn\n')
    assert json.loads(run()) == before
    run('setup', answer='image\ngemini\n1\ny\n')
    after = json.loads(run())['settings']
    assert after == {**before['settings'], 'image_provider': 'gemini', 'image_model': 'gemini-nano-banana-3'}
    assert 'Nano Banana 3' in run('status')
    run('setup', 'image', answer='openai\n2\ny\n')
    assert json.loads(run())['settings']['image_model'] == 'gpt-image-2.6-sunburst'
    run('setup', 'image', answer='gemini\ncustom\nmy-image\ny\n')
    run('setup', 'vision', answer='gemini\n\ny\n')
    run('setup', 'audio', answer='other-audio\ny\n')
    Path('media.json').write_text('{"vision_model": "custom-reader"}')
    settings = json.loads(run('--settings', 'media.json'))['settings']
    assert settings == {'image_provider': 'gemini', 'image_model': 'my-image', 'vision_provider': 'gemini',
                        'vision_model': 'custom-reader', 'audio_model': 'other-audio'}
    run('--settings', 'media.json', 'status', code=2)
    assert workspace == []


@pytest.mark.parametrize('kind,args,expected', [
    ('image', ['--prompt', 'A garden'], 'Image saved to'),
    ('vision', ['--file', 'file.pdf'], 'The PDF summary.'),
    ('audio', ['--file', 'sound.wav'], 'Sample audio transcript.'),
])
def test_single_paid_request_and_health(workspace, kind, args, expected, monkeypatch):
    Path('choices.json').write_text('{"vision_provider":"gemini","image_provider":"gemini"}')
    run('--settings', 'choices.json')
    with monkeypatch.context() as patch:
        patch.setattr(MediaService, 'upload', lambda *a: pytest.fail('Cancelled check stored a file'))
        assert 'No request sent' in run('test', kind, *args, answer='\n')
    assert not workspace
    output = run('test', kind, *args, answer='y\n')
    assert 'Check passed' in output and expected in output
    health = json.loads(run())['health']
    assert health[kind]['state'] == 'verified'
    assert all(v['state'] == 'untested' for k, v in health.items() if k != kind)
    assert len(workspace) == 1


def test_reject_invalid_or_disabled_input_before_sending(workspace):
    run('test', 'video', code=2)
    run('test', 'image', '--size', 'invalid', code=2)
    run('test', 'audio', '--file', 'file.pdf', '--live', code=2)
    run('test', 'vision', '--file', 'sound.wav', '--live', code=2)
    run('test', 'vision', '--file', 'missing.pdf', '--live', code=2)
    run('setup', 'vision', answer='anthropic\n\ny\n')
    assert 'No request sent' in run('test', 'vision', '--file', 'file.pdf', '--live', code=1)
    assert workspace == []


def test_failure_does_not_echo_provider_body(workspace, monkeypatch):
    def rate_limit(self, request):
        workspace.append(request.url.path)
        return httpx.Response(429, json={'error': 'fake-google-secret'})

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', rate_limit)
    run('setup', 'vision', answer='gemini\n\ny\n')
    assert 'quotas' in run('test', 'vision', '--live', answer='file.pdf\n', code=1)
    assert json.loads(run())['health']['vision']['state'] == 'failed'
    assert len(workspace) == 1


def test_changed_model_does_not_charge(workspace, monkeypatch):
    original = MediaService.generate_image

    def switched(self, *args, **kwargs):
        self.save_settings({'image_provider': 'gemini'})
        return original(self, *args, **kwargs)

    monkeypatch.setattr(MediaService, 'generate_image', switched)
    assert 'settings changed' in run('test', 'image', answer='A garden\ny\n', code=1)
    assert workspace == []
