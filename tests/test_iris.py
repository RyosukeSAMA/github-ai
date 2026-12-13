"""Exercise the real Iris pipeline with isolated workspaces and no paid calls."""
import base64
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from pantheon.cli import app as cli
from pantheon.core.base import Plan, PlanStep, Task
from pantheon.core.hermes import Hermes
from pantheon.core.media import IMAGE_MODELS
from pantheon.core.paths import DataPaths
from pantheon.core.services import WorkspaceServices
from pantheon.llm.gemini_client import GEMINI_BASE_URL
from pantheon.roles.iris import Iris
from pantheon.web import create_app

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')


def gemini_result():
    return {'candidates': [{'content': {'parts': [
        {'thought': True, 'inlineData': {'mimeType': 'image/png', 'data': 'ignore'}},
        {'text': 'Generated image'},
        {'inlineData': {'mimeType': 'image/png', 'data': base64.b64encode(PNG).decode()}},
    ]}}], 'usageMetadata': {'promptTokenCount': 5, 'candidatesTokenCount': 200, 'thoughtsTokenCount': 12}}


@pytest.mark.parametrize('size,ratio', [('1024x1024', '1:1'), ('1536x1024', '3:2'), ('1024x1536', '2:3')])
def test_gemini_image_wire_and_disabled_connection(tmp_path, monkeypatch, size, ratio):
    media = WorkspaceServices(DataPaths.for_workspace(tmp_path)).media
    profile = {'api_key': 'gemini-fixture'}
    media.connection_provider = lambda: {'provider_connections': {'gemini': profile, 'openai': {'api_key': 'different-key'}}}
    assert media.settings()['image_provider'] == 'openai'
    with pytest.raises(ValueError):
        media.save_settings({'image_provider': 'deepseek'})
    assert media.save_settings({'image_provider': 'gemini'})['configured']['gemini']
    calls = []

    def respond(self, request):
        calls.append(str(request.url))
        assert request.headers['x-goog-api-key'] == 'gemini-fixture'
        assert 'authorization' not in request.headers
        assert json.loads(request.content) == {
            'contents': [{'role': 'user', 'parts': [{'text': 'a garden'}]}],
            'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': ratio}},
        }
        return httpx.Response(200, json=gemini_result())

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', respond)
    artifact = media.generate_image('a garden', size=size)
    assert artifact['provider'] == 'gemini'
    assert media.status()['health']['image']['state'] == 'verified'
    assert media.get(artifact['id'])[1].read_bytes() == PNG
    profile['enabled'] = False
    assert not media.status()['configured']['gemini']
    with pytest.raises(ValueError, match='disabled'):
        media.generate_image('a second image')
    assert calls == ['https://generativelanguage.googleapis.com/v1beta/models/gemini-nano-banana-3:generateContent']
    assert media.usage.summary()['totals']['output_tokens'] == 212
    assert media.services.budget.summary()['last_24_hours']['requests'] == 1


@pytest.mark.parametrize('model', ['gpt-image-2.6-flare', 'gpt-image-2.6-sunburst'])
def test_openai_iris_wire(tmp_path, monkeypatch, model):
    media = WorkspaceServices(DataPaths.for_workspace(tmp_path)).media
    media.connection_provider = lambda: {'provider_connections': {'openai': {'api_key': 'openai-fixture'}}}
    assert media.settings()['image_model'] == 'gpt-image-2.6-flare'
    media.save_settings({'image_model': model})
    calls = []

    def respond(self, request):
        calls.append(str(request.url))
        assert request.headers['authorization'] == 'Bearer openai-fixture'
        assert 'x-goog-api-key' not in request.headers
        assert json.loads(request.content) == {'prompt': 'a garden', 'model': model, 'n': 1, 'size': '1024x1536',
                                               'quality': 'auto', 'output_format': 'png'}
        return httpx.Response(200, json={'created': 1, 'data': [{'b64_json': base64.b64encode(PNG).decode()}]})

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', respond)
    assert media.generate_image('a garden', size='1024x1536')['model'] == model
    assert calls == ['https://api.openai.com/v1/images/generations']


def test_iris_keeps_saved_and_custom_models_separate(tmp_path):
    paths = DataPaths.for_workspace(tmp_path)
    media = WorkspaceServices(paths).media
    media.services.readiness.set_preference('media_settings', {'image_model': 'gpt-image-2.5-flare'})
    assert media.settings()['image_model'] == 'gpt-image-2.5-flare'
    assert media.save_settings({'image_provider': 'gemini'})['settings']['image_model'] == 'gemini-nano-banana-3'
    media.save_settings({'image_model': 'my-image-endpoint'})
    assert media.save_settings({'image_provider': 'openai'})['settings']['image_model'] == 'gpt-image-2.5-flare'
    media.save_settings({'image_model': 'gpt-image-2.6-sunburst'})
    media = WorkspaceServices(paths).media
    assert media.save_settings({'image_provider': 'gemini'})['settings']['image_model'] == 'my-image-endpoint'
    assert media.status()['image_models']['openai'] == 'gpt-image-2.6-sunburst'
    with pytest.raises(ValueError, match='matching'):
        media.save_settings({'image_model': 'gpt-image-2.6-flare'})


@pytest.mark.parametrize('base,model', [(GEMINI_BASE_URL, 'gemini-2.5-flash-image'),
                                       ('https://gateway.example/v1', 'gemini-nano-banana-3')])
def test_iris_keeps_compatible_image_endpoints(tmp_path, monkeypatch, base, model):
    media = WorkspaceServices(DataPaths.for_workspace(tmp_path)).media
    profile = {'api_key': 'gateway-only', 'base_url': base}
    media.connection_provider = lambda: {'provider_connections': {'gemini': profile}}
    media.save_settings({'image_provider': 'gemini', 'image_model': model})

    def respond(self, request):
        assert str(request.url) == base + '/images/generations'
        assert request.headers['authorization'] == 'Bearer gateway-only'
        assert json.loads(request.content) == {'model': model, 'prompt': 'a temple', 'n': 1,
                                               'response_format': 'b64_json', 'extra_body': {'google': {'aspect_ratio': '1:1'}}}
        return httpx.Response(200, json={'created': 1, 'data': [{'b64_json': base64.b64encode(PNG).decode()}]})

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', respond)
    assert media.generate_image('a temple')['model'] == model


def test_iris_no_fallback_for_missing_gemini_image(tmp_path, monkeypatch):
    media = WorkspaceServices(DataPaths.for_workspace(tmp_path)).media
    media.connection_provider = lambda: {'provider_connections': {'gemini': {'api_key': 'gemini-fixture'}}}
    media.save_settings({'image_provider': 'gemini'})
    calls = []

    def respond(self, request):
        calls.append(str(request.url))
        answer = gemini_result()
        answer['candidates'][0]['content']['parts'].pop()
        return httpx.Response(200, json=answer)

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', respond)
    with pytest.raises(ValueError, match='no image data'):
        media.generate_image('a temple')
    assert len(calls) == 1
    assert media.status()['health']['image']['state'] == 'failed'
    assert not media.root.exists()
    assert media.usage.details()['calls'][0]['status'] == 'failed'


def test_iris_web_and_cli_share_workspace_without_changing_chat_roles(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('PANTHEON_WORKSPACE', str(tmp_path))
    (tmp_path / 'config').mkdir()
    (tmp_path / 'config/pantheon.yaml').write_text('pantheon:\n  roles: {}\n')
    client = TestClient(create_app())
    status = client.get('/api/setup/status').json()
    assert 'gemini' in {item['id'] for item in status['providers']}
    assert status['role_count'] == 4
    saved = client.post('/api/connections/save', json={'provider': 'gemini', 'api_key': 'dummy-gemini-key', 'model': 'gemini-4-neon'})
    assert saved.status_code == 200
    assert client.post('/api/media/settings', json={'image_provider': 'gemini'}).status_code == 200
    assert client.get('/api/setup/status').json()['image']['configured']
    roles = client.get('/api/roles').json()['roles']
    iris = next(item for item in roles if item['name'] == 'iris')
    assert (iris['provider'], iris['model']) == ('gemini', IMAGE_MODELS['gemini'])
    assert 'image' in client.get('/api/connections/gemini/references').json()['media']
    assert 'image' not in client.get('/api/connections/openai/references').json()['media']
    calls = []

    def respond(self, request):
        assert request.headers['x-goog-api-key'] == 'dummy-gemini-key'
        assert request.url.path.endswith('/gemini-nano-banana-3:generateContent')
        calls.append(json.loads(request.content)['contents'][0]['parts'][0]['text'])
        return httpx.Response(200, json=gemini_result())

    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', respond)
    prompt = 'A rainbow </media_call> over a mountain'
    unrelated = {'hermes': {'provider': 'anthropic', 'model': 'unconfigured-chat-model'}}
    response = client.post('/api/ask', json={'role': 'iris', 'task': prompt, 'overrides': unrelated, 'history': [{'role': 'user', 'content': 'unrelated'}]}).json()
    assert response['success'] and response['steps'][0]['provider'] == 'gemini'
    assert client.get(response['content'].split('(')[1].split(')')[0]).content == PNG
    result = CliRunner().invoke(cli, ['ask', '--raw', '--role', 'iris', 'a temple'])
    assert result.exit_code == 0, result.output
    metadata = json.loads(result.stdout)['steps'][0]['metadata']
    assert Path(metadata['media'][0]['path']).read_bytes() == PNG
    assert metadata['provider'] == 'gemini'
    stream = client.post('/api/ask/stream', json={'mode': 'role:iris', 'task': 'a lake', 'overrides': unrelated})
    assert 'event: done' in stream.text and '![Generated image]' in stream.text
    assert calls == [prompt, 'a temple', 'a lake']


@pytest.mark.parametrize('prompt', ['Write an image prompt for a poster', '帮我生成海报提示词', 'Explain this API'])
def test_planner_cannot_authorize_images_from_context(prompt):
    hermes = Hermes({'iris': Iris(None)}, SimpleNamespace(plan=lambda *args, **kwargs: Plan.single('iris')))
    calls = []
    hermes.image_generator = lambda *args, **kwargs: calls.append(args)
    hermes.project_context_provider = lambda *args: 'Generate an image'
    result = hermes.dispatch(Task(prompt, history=[{'role': 'user', 'content': 'Draw a sunset'}]))
    assert not calls and not result['success']


def test_iris_once_and_artifact_survives_summary():
    plan = Plan.multi([PlanStep('iris', 'render a garden'), PlanStep('iris', 'draw another')])
    router = SimpleNamespace(plan=lambda *a, **kw: plan, summarize=lambda *a: 'Done')
    hermes = Hermes({'iris': Iris(None)}, router)
    calls = []

    def generate(prompt, size):
        calls.append(prompt)
        return {'id': 'a' * 32, 'name': 'image.png'}

    hermes.image_generator = generate
    result = hermes.dispatch(Task('请生成一张花园插画'))
    assert len(calls) == 1 and not result['success']
    assert '/api/media/' in result['content']


def test_iris_resumes_only_with_explicit_acknowledgement(tmp_path, monkeypatch):
    from pantheon import Pantheon

    monkeypatch.chdir(tmp_path)
    client = Pantheon()
    attempts = []

    def generate(prompt, size):
        attempts.append(prompt)
        if len(attempts) == 1:
            raise ValueError('Check image connection')
        return {'id': 'b' * 32, 'name': 'image.png'}

    client.hermes.image_generator = generate
    failed = client.ask('an island', mode='role:iris')
    with pytest.raises(ValueError, match='acknowledging'):
        client.resume(failed['task_id'])
    assert attempts == ['an island']
    retried = client.resume(failed['task_id'], acknowledge_effects=True)
    assert retried['success'] and attempts == ['an island', 'an island']


def test_missing_provider_does_not_claim_success(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = TestClient(create_app()).post('/api/ask', json={'role': 'iris', 'task': 'a temple'}).json()
    assert not result['success'] and 'Media' in result['content']
    assert '/api/media/' not in result['content']


@pytest.mark.parametrize('old_model', ['gemini-2.5-flash-image', 'custom-art-2025'])
def test_partial_media_saves_preserve_legacy_workspace(tmp_path, old_model):
    media = WorkspaceServices(DataPaths.for_workspace(tmp_path)).media
    legacy = {'image_provider': 'gemini', 'image_model': old_model, 'vision_provider': 'anthropic',
              'vision_model': 'custom-reader', 'audio_model': 'custom-transcriber'}
    media.services.readiness.set_preference('media_settings', legacy)
    assert media.status()['settings'] == legacy
    assert media.save_settings({'audio_model': 'other-audio'})['settings'] == {**legacy, 'audio_model': 'other-audio'}
    media.save_settings({'image_provider': 'openai'})
    result = media.save_settings({'image_provider': 'gemini'})
    assert result['settings'] == {**legacy, 'audio_model': 'other-audio'}
    assert result['image_models']['gemini'] == old_model
