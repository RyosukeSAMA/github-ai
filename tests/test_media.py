import base64
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from pantheon.core.base import Task, TaskResult
from pantheon.core.budgets import TASK_ID, BudgetExceededError
from pantheon.core.hermes import Hermes
from pantheon.core.paths import DataPaths
from pantheon.core.services import WorkspaceServices
from pantheon.web import create_app

PNG = b'\x89PNG\r\n\x1a\n' + b'fixture'
PDF = b'%PDF-1.7\nfixture'
WAV = b'RIFF' + b'\x00' * 4 + b'WAVE' + b'fixture'


def service(tmp_path):
    return WorkspaceServices(DataPaths.for_workspace(tmp_path)).media


def test_private_files_validate_type_size_ids_and_workspace(tmp_path):
    media = service(tmp_path)
    artifact = media.upload('test.png', PNG)
    meta, path = media.get(artifact['id'])
    assert path.read_bytes() == PNG
    assert meta['type'] == 'image/png'
    if __import__('os').name != 'nt':
        assert path.stat().st_mode & 0o777 == 0o600
    for name, data in [('test.png', PDF), ('test.html', b'<script>'), ('test.pdf', b'x' * (8 * 1024 * 1024 + 1))]:
        with pytest.raises(ValueError):
            media.upload(name, data)
    with pytest.raises(ValueError):
        media.get('../../.env')
    with pytest.raises(ValueError):
        service(tmp_path / 'other').get(artifact['id'])
    with pytest.raises(ValueError):
        media.validate_attachments([artifact['id']] * 2)
    audio = media.upload('sample.wav', WAV)
    with pytest.raises(ValueError, match='Chat attachments'):
        media.validate_attachments([audio['id']])


def test_provider_payloads_and_media_budget(tmp_path, monkeypatch):
    media = service(tmp_path)
    calls = []
    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(output_text='visible evidence', content=[SimpleNamespace(text='visible evidence')], usage=SimpleNamespace(input_tokens=20, output_tokens=5))
    client = SimpleNamespace(responses=SimpleNamespace(create=create), messages=SimpleNamespace(create=create))
    monkeypatch.setattr(media, 'connection', lambda provider: client)
    image = media.upload('sample.png', PNG)
    pdf = media.upload('sample.pdf', PDF)
    task = Task('summarize', attachments=[image['id'], pdf['id']])
    media.services.budget.save_policy({'task_usd': 1, 'operation_prices': {'openai/gpt-6-astra': .1, 'anthropic/claude-opus-5-5': .2}})
    token = TASK_ID.set(task.task_id)
    try:
        assert 'visible evidence' in media.understand(task)
    finally:
        TASK_ID.reset(token)
    blocks = calls[0]['input'][0]['content']
    assert blocks[0]['image_url'].startswith('data:image/png;base64,')
    assert blocks[1]['file_data'].startswith('data:application/pdf;base64,')
    media.save_settings({'vision_provider': 'anthropic', 'vision_model': 'claude-opus-5-5'})
    media.understand(task)
    blocks = calls[1]['messages'][0]['content']
    assert [block['type'] for block in blocks] == ['image', 'document', 'text']
    assert blocks[1]['source']['media_type'] == 'application/pdf'
    assert media.services.budget.summary()['last_24_hours']['estimated_usd'] == pytest.approx(.3)
    media.services.budget.save_policy({'daily_requests': 2})
    with pytest.raises(BudgetExceededError):
        media.understand(task)
    assert len(calls) == 2


def test_generation_transcription_outputs_and_no_foreign_provider_key(tmp_path, monkeypatch):
    media = service(tmp_path)
    # DeepSeek uses the OpenAI adapter, but its key must never become the OpenAI media key.
    media.connection_provider = lambda: {'llm_providers': {'openai': {'provider_id': 'deepseek', 'api_key': 'deepseek-test'}}}
    assert not media.status()['configured']['openai']
    media.connection_provider = lambda: {'llm_providers': {'openai': {'base_url': 'https://api.deepseek.com', 'api_key': 'legacy-deepseek-test'}}}
    assert not media.status()['configured']['openai']
    with pytest.raises(ValueError, match='Openai API key'):
        media.connection('openai')
    calls = []
    def generate(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(PNG).decode())])
    def transcribe(**kwargs):
        assert kwargs['file'][1].read() == WAV
        return SimpleNamespace(text='a useful transcript')
    client = SimpleNamespace(images=SimpleNamespace(generate=generate), audio=SimpleNamespace(transcriptions=SimpleNamespace(create=transcribe)))
    monkeypatch.setattr(media, 'connection', lambda _: client)
    output = media.generate_image('a temple')
    assert media.get(output['id'])[1].read_bytes() == PNG
    transcript = media.transcribe(media.upload('voice.wav', WAV)['id'])
    assert transcript['text'] == 'a useful transcript'
    assert media.get(transcript['artifact']['id'])[1].read_text() == transcript['text']
    assert calls[0]['model'] == 'gpt-image-2.6-flare'
    media.services.budget.save_policy({'daily_usd': 1})
    with pytest.raises(BudgetExceededError, match='No price'):
        media.generate_image('a temple')
    assert len(calls) == 1


def test_understanding_checkpoint_avoids_second_vision_request(tmp_path):
    media = service(tmp_path)
    calls = []
    class Agent:
        name = 'athena'
        description = 'research'
        config = {}
        def run(self, task, context=None):
            assert '<attachment_data>' in task.content
            return TaskResult('athena', 'provider failure', success=False)
    hermes = Hermes({'athena': Agent()}, SimpleNamespace())
    hermes.task_store = media.services.tasks
    def understand(task):
        calls.append(task.task_id)
        return '<attachment_data>evidence</attachment_data>'
    hermes.attachment_processor = understand
    original = Task('summarize', mode='role:athena', attachments=['fake'])
    hermes.dispatch(original)
    checkpoint = hermes.task_store.get(original.task_id)['data']['checkpoint']
    assert checkpoint['task']['content'] == 'summarize'
    assert checkpoint['task']['attachments'] == ['fake']
    hermes.dispatch(Task('summarize', mode='role:athena', attachments=['fake']), resume_checkpoint=checkpoint)
    assert calls == [original.task_id]


def test_media_web_upload_and_auth_without_paid_requests(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client = TestClient(create_app())
    upload = client.post('/api/media/upload?filename=sample.pdf', content=PDF)
    assert upload.status_code == 200
    identity = upload.json()['id']
    response = client.get(f'/api/media/{identity}/file')
    assert response.content == PDF
    assert response.headers['x-content-type-options'] == 'nosniff'
    assert client.post('/api/media/upload?filename=sample.png', content=PDF).status_code == 400
    assert client.post('/api/media/settings', json={'vision_provider': 'deepseek'}).status_code == 400
    assert client.post('/api/media/generate', json={'prompt': 'temple'}).status_code == 400
    assert client.get('/api/budgets').json()['last_24_hours']['requests'] == 0
    (tmp_path / '.env').write_text('PANTHEON_UI_AUTH_ENABLED=1\nPANTHEON_UI_PASSWORD=secret\n')
    for url in ['/api/media', f'/api/media/{identity}/file']:
        assert client.get(url).status_code == 401
    assert client.post('/api/media/upload?filename=sample.pdf', content=PDF).status_code == 401
    assert client.post('/api/media/generate', json={'prompt': 'temple'}).status_code == 401
    assert client.post('/api/media/transcribe', json={'id': identity}).status_code == 401
    assert client.post('/api/media/inspect', json={'id': identity}).status_code == 401


def test_apollo_native_image_is_real_artifact_and_checkpoints_side_effect(tmp_path):
    media = service(tmp_path)
    class Agent:
        name = 'apollo'
        config = {}
        def run(self, task, context=None):
            return TaskResult('apollo', '<media_call>{"prompt":"a temple"}</media_call>')
    hermes = Hermes({'apollo': Agent()}, SimpleNamespace())
    hermes.task_store = media.services.tasks
    calls = []
    def generate(prompt, size):
        calls.append(prompt)
        return {'id': 'a' * 32, 'name': 'image.png'}
    hermes.image_generator = generate
    task = Task('Generate an image of a temple', mode='role:apollo')
    result = hermes.dispatch(task)
    assert calls == ['a temple']
    assert '/api/media/' in result['content']
    assert result['steps'][0].metadata['media'][0]['id'] == 'a' * 32
    checkpoint = hermes.task_store.get(task.task_id)['data']['checkpoint']
    assert checkpoint['effects']['1'][0]['kind'] == 'image_generation'


def test_gemini_vision_uses_stateless_files_and_separate_evidence(tmp_path, monkeypatch):
    import json

    import httpx

    from pantheon.llm.gemini_client import GEMINI_BASE_URL, GEMINI_DEFAULT_MODEL

    media = service(tmp_path)
    profile = {'api_key': 'unit-gemini-only'}
    media.connection_provider = lambda: {'provider_connections': {'gemini': profile}}
    media.save_settings({'image_provider': 'gemini'})
    saved = media.save_settings({'vision_provider': 'gemini'})
    assert saved['settings']['vision_model'] == GEMINI_DEFAULT_MODEL
    assert saved['settings']['image_model'] == 'gemini-nano-banana-3'
    assert saved['health']['vision']['state'] == 'untested'
    assert 'unit-gemini-only' not in json.dumps(saved)
    media.services.readiness.record('gemini', GEMINI_DEFAULT_MODEL, GEMINI_BASE_URL, profile['api_key'], True)
    assert media.status()['health']['vision']['state'] == 'untested'
    assert media.status()['health']['image']['state'] == 'untested'
    files = [media.upload('photo.png', PNG)['id'], media.upload('memo.pdf', PDF)['id']]
    calls = []

    def reply(self, request):
        assert request.url == 'https://generativelanguage.googleapis.com/v1beta/interactions'
        assert request.headers['x-goog-api-key'] == 'unit-gemini-only'
        assert request.headers['api-revision'] == '2026-05-20'
        body = json.loads(request.content)
        calls.append(body)
        assert body['store'] is False and body['model'] == GEMINI_DEFAULT_MODEL
        assert [entry['type'] for entry in body['input']] == ['image', 'document', 'text']
        assert body['input'][0]['mime_type'] == 'image/png'
        assert body['input'][1]['mime_type'] == 'application/pdf'
        assert base64.b64decode(body['input'][1]['data']) == PDF
        assert body['input'][2]['text'] == 'summarize'
        return httpx.Response(200, json={'status': 'completed', 'steps': [
            {'type': 'thought', 'content': [{'type': 'text', 'text': 'private'}]},
            {'type': 'model_output', 'content': [{'type': 'text', 'text': 'visible evidence'}]},
        ], 'usage': {'total_input_tokens': 12, 'total_output_tokens': 4, 'total_thought_tokens': 3}})

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', reply)
    text = media.understand(Task('summarize', attachments=files))
    assert 'visible evidence' in text and 'private' not in text
    health = media.status()['health']
    assert health['vision']['state'] == 'verified' and health['vision']['checked_at']
    assert health['image']['state'] == 'untested'
    usage = media.usage.details()['calls'][0]
    assert (usage['phase'], usage['input_tokens'], usage['output_tokens']) == ('vision', 12, 7)
    profile['api_key'] = 'changed'
    assert media.status()['health']['vision']['state'] == 'untested'
    profile['enabled'] = False
    assert media.status()['health']['vision']['state'] == 'disabled'
    profile.update(enabled=True, base_url='https://example.invalid/v1')
    with pytest.raises(ValueError, match='endpoint'):
        media.inspect_files(files, 'summarize')
    assert len(calls) == 1


def test_media_web_gemini_file_check_guard_and_partial_saves(tmp_path, monkeypatch):
    import httpx

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('PANTHEON_WORKSPACE', str(tmp_path))
    (tmp_path / 'config').mkdir()
    (tmp_path / 'config/pantheon.yaml').write_text('pantheon:\n  roles: {}\n')
    client = TestClient(create_app())
    choice = {'provider': 'gemini', 'model': 'gemini-4-hydrogen'}
    resp = client.post('/api/connections/save', json={**choice, 'api_key': 'test-fake-key'})
    assert resp.status_code == 200
    statuses = client.post('/api/models/status', json={'overrides': {'athena': choice}}).json()['role_statuses']
    assert next(r for r in statuses if r['role'] == 'athena')['provider'] == 'gemini'
    assert client.post('/api/media/settings', json={'audio_model': 'test-audio'}).status_code == 200
    saved = client.post('/api/media/settings', json={'vision_provider': 'gemini'}).json()
    assert saved['settings']['audio_model'] == 'test-audio'
    assert saved['health']['vision']['state'] == 'untested'
    for invalid in [{'vision_model': 'gemini-nano-banana-3'}, {'vision_provider': []}]:
        assert client.post('/api/media/settings', json=invalid).status_code == 400
    file = client.post('/api/media/upload?filename=sample.pdf', content=PDF).json()
    body = {**choice, 'id': file['id']}
    calls = []

    def respond(self, request):
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(429, json={'error': 'test-fake-key'})
        return httpx.Response(200, json={'status': 'completed', 'steps': [
            {'type': 'model_output', 'content': [{'type': 'text', 'text': 'A sample PDF.'}]}]})

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', respond)
    stale = client.post('/api/media/inspect', json={**body, 'provider': 'openai'})
    assert stale.status_code == 400 and 'changed' in stale.text
    assert client.post('/api/media/generate', json={**choice, 'prompt': 'test'}).status_code == 400
    assert not calls
    error = client.post('/api/media/inspect', json=body)
    assert error.status_code == 502 and 'quota' in error.text and 'test-fake-key' not in error.text
    assert client.get('/api/media').json()['health']['vision']['state'] == 'failed'
    assert client.post('/api/media/inspect', json=body).json()['text'] == 'A sample PDF.'
    assert client.get('/api/media').json()['health']['vision']['state'] == 'verified'
    assert len(calls) == 2
