import asyncio
import json
import threading
import time

import pytest
from fastapi.testclient import TestClient
from starlette.responses import StreamingResponse

from pantheon.web.app import create_app


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    monkeypatch.setenv('PANTHEON_WORKSPACE', str(tmp_path))
    monkeypatch.setenv('PANTHEON_DATA_DIR', str(tmp_path / 'data'))
    app = create_app()
    with TestClient(app) as client:
        client.headers['x-pantheon-desktop-token'] = app.state.desktop.token
        yield client, app.state.desktop, tmp_path


def make_session(client):
    response = client.post('/api/desktop/sessions', json={'title': 'Real task'})
    assert response.status_code == 200, response.text
    return response.json()


def test_desktop_capability_is_required_and_private(desktop):
    client, runtime, root = desktop
    identity = client.get('/api/desktop/identity?challenge=one').json()
    assert identity['workspace'] == str(root)
    assert identity['challenge'] == 'one'
    assert identity['api_revision'] == 4
    assert 'token' not in identity
    assert json.loads(runtime.descriptor.read_text())['token'] == runtime.token
    client.headers.pop('x-pantheon-desktop-token')
    assert client.get('/api/desktop/sessions').status_code == 401
    assert client.get('/api/health').status_code == 200


def test_session_edits_conflict_and_preserve_other_conversations(desktop):
    client, runtime, root = desktop
    first, second = make_session(client), make_session(client)
    response = client.patch('/api/desktop/sessions/'+first['id'], json={'expected_version': 0, 'draft': 'A', 'pinned': True})
    assert response.status_code == 200
    assert client.patch('/api/desktop/sessions/'+first['id'], json={'expected_version': 0, 'draft': 'stale'}).status_code == 409
    assert runtime.session(first['id'])['draft'] == 'A'
    assert runtime.session(second['id'])['draft'] == ''
    saved = json.loads((runtime.services.paths.state/'conversations.json').read_text())
    assert len(saved['sessions']) == 2
    assert client.get('/api/desktop/search?query=A').json()['sessions']


def test_file_review_detects_external_edits_and_uses_actual_content(desktop):
    client, runtime, root = desktop
    target = root/'document.txt'
    target.write_text('original\n')
    current = client.get('/api/desktop/file?path=document.txt').json()
    request = client.post('/api/desktop/reviews', json={'path': 'document.txt','content':'reviewed\n','expected_hash':current['hash']})
    assert request.status_code == 200
    review = request.json()
    assert '-original' in review['diff'] and '+reviewed' in review['diff']
    assert target.read_text() == 'original\n'
    target.write_text('external\n')
    assert client.post('/api/desktop/reviews/'+review['id']+'/accept').status_code == 409
    assert target.read_text() == 'external\n'
    fresh = client.post('/api/desktop/reviews', json={'path':'document.txt','content':'final\n'}).json()
    assert client.post('/api/desktop/reviews/'+fresh['id']+'/accept').json()['saved']
    assert target.read_text() == 'final\n'
    assert client.post('/api/desktop/reviews/'+fresh['id']+'/accept').status_code == 409
    assert client.get('/api/desktop/file?path=.env').status_code == 403
    assert client.post('/api/desktop/reviews',json={'path':'../outside','content':'x'}).status_code == 403


def test_detached_run_is_idempotent_and_keeps_new_draft(desktop):
    client, runtime, root = desktop
    gate = threading.Event()
    calls = []
    async def ask(req):
        calls.append(req.task)
        async def events():
            yield 'event: start\ndata: {"task_id":"core-task"}\n\n'
            while not gate.is_set():
                await asyncio.sleep(.01)
            yield 'event: done\ndata: '+json.dumps({'status':'completed','success':True,'content':'# Real output\n```html\n<h1>Ready</h1>\n```'})+'\n\n'
        return StreamingResponse(events())
    runtime.ask = ask
    session = make_session(client)
    request = {'request_id':'unique-request-1','prompt':'Build it','expected_version':0}
    first = client.post('/api/desktop/sessions/'+session['id']+'/runs',json=request)
    assert first.status_code == 200, first.text
    second = client.post('/api/desktop/sessions/'+session['id']+'/runs',json=request)
    assert second.json()['id'] == first.json()['id']
    current = runtime.session(session['id'])
    assert client.patch('/api/desktop/sessions/'+session['id'],json={'draft':'Next task','expected_version':current['desktop_version']}).status_code == 200
    gate.set()
    for _ in range(100):
        run = runtime.run(first.json()['id'])
        if run['status'] == 'completed':
            break
        time.sleep(.01)
    assert run['status'] == 'completed'
    assert calls == ['Build it']
    assert runtime.session(session['id'])['draft'] == 'Next task'
    for _ in range(100):
        artifacts = client.get('/api/desktop/artifacts').json()['artifacts']
        if len(artifacts) == 2:
            break
        time.sleep(.01)
    assert len(artifacts) == 2
    assert all('content' not in item for item in artifacts)
    assert client.get('/api/desktop/artifacts/'+artifacts[0]['id']).json()['content']


def test_git_worktree_is_explicit_and_starts_from_commit(desktop):
    import subprocess
    client, runtime, root = desktop
    subprocess.run(['git','init',str(root)],check=True,capture_output=True)
    subprocess.run(['git','-C',str(root),'-c','user.name=Test','-c','user.email=test@example.com','commit','--allow-empty','-m','Initial'],check=True,capture_output=True)
    assert client.get('/api/desktop/git').json()['available']
    response = client.post('/api/desktop/git/worktrees',json={'base':'HEAD'})
    assert response.status_code == 200, response.text
    assert response.json()['branch'].startswith('pantheon/')
    assert client.post('/api/desktop/git/worktrees',json={'base':'--help'}).status_code == 400


def test_recovery_reconciles_completed_core_result_without_reexecution(desktop):
    client, runtime, root = desktop
    session = make_session(client)
    runtime.services.tasks.start('finished-core', 'recover', 'auto')
    content = 'Complete saved answer\n```html\n<h1>Recovered</h1>\n```'
    runtime.services.tasks.finish('finished-core', 'completed', content)
    with runtime.db() as db:
        db.execute('INSERT INTO runs VALUES (?,?,?,?,?,?,?,?)', ('lost-final','recover-request',session['id'],'finished-core','running',time.time(),time.time(),'{}'))
    runtime.start('127.0.0.1', 1234)
    assert runtime.run('lost-final')['status'] == 'completed'
    assert runtime.run('lost-final')['data']['result']['content'] == content
    assert runtime.session(session['id'])['messages'][0]['text'] == content
    assert len(runtime.artifacts()) == 2
    runtime.start('127.0.0.1', 1234)
    assert len(runtime.session(session['id'])['messages']) == 1
    assert len(runtime.artifacts()) == 2


def test_attachment_draft_survives_reload_and_invalid_request_is_rejected(desktop):
    import base64
    client, runtime, root = desktop
    session = make_session(client)
    raw = b'%PDF-1.4\nminimal attachment'
    uploaded = client.post('/api/desktop/attachments',json={'name':'sample.pdf','data':base64.b64encode(raw).decode()})
    assert uploaded.status_code == 200, uploaded.text
    identity = uploaded.json()['id']
    assert client.patch('/api/desktop/sessions/'+session['id'],json={'expected_version':0,'attachment_draft':[identity]}).status_code == 200
    detail = client.get('/api/desktop/sessions/'+session['id']).json()
    assert detail['attachments'][0]['name'] == 'sample.pdf'
    result = client.post('/api/desktop/sessions/'+session['id']+'/runs',json={'request_id':'invalid-request','prompt':'hello','attachments':'bad'})
    assert result.status_code == 400
    assert runtime.runs() == []


def test_remote_desktop_requires_web_auth_and_shares_saved_sessions(tmp_path, monkeypatch):
    monkeypatch.setenv('PANTHEON_WORKSPACE', str(tmp_path))
    monkeypatch.setenv('PANTHEON_DATA_DIR', str(tmp_path / 'data'))
    monkeypatch.setenv('PANTHEON_STATE_MODE', 'workspace')
    monkeypatch.setenv('PANTHEON_UI_AUTH_ENABLED', 'true')
    monkeypatch.setenv('PANTHEON_UI_USERNAME', 'desktop-test')
    monkeypatch.setenv('PANTHEON_UI_PASSWORD', 'isolated-test-password')
    app = create_app(bind_host='0.0.0.0')
    with TestClient(app, base_url='http://127.0.0.1') as first:
        first.headers['x-pantheon-desktop-token'] = app.state.desktop.token
        assert first.get('/api/desktop/sessions').status_code == 401  # A local token cannot authorize a remote bind.
        assert first.post('/api/auth/login',json={'username':'desktop-test','password':'isolated-test-password'}).status_code == 200
        saved = make_session(first)
        second = TestClient(app, base_url='http://127.0.0.1')
        assert second.get('/api/desktop/sessions').status_code == 401
        assert second.post('/api/auth/login',json={'username':'desktop-test','password':'isolated-test-password'}).status_code == 200
        assert second.get('/api/desktop/sessions').json()['sessions'][0]['id'] == saved['id']
        assert second.patch('/api/desktop/sessions/'+saved['id'],json={'expected_version':0,'draft':'from another device'}).status_code == 200
        assert first.get('/api/desktop/sessions/'+saved['id']).json()['draft'] == 'from another device'
        second.close()


def test_review_writes_the_exact_previewed_line_endings(desktop):
    client, runtime, root = desktop
    content = 'one\ntwo\r\nthree\n'
    review = client.post('/api/desktop/reviews',json={'path':'line-endings.txt','content':content}).json()
    saved = client.post('/api/desktop/reviews/'+review['id']+'/accept')
    assert saved.status_code == 200
    assert (root/'line-endings.txt').read_bytes() == content.encode('utf-8')


def test_file_history_compares_and_restores_only_after_fresh_review(desktop):
    client, runtime, root = desktop
    target = root / 'versions.txt'
    target.write_bytes(b'original\r\n')
    saved = client.post('/api/desktop/reviews', json={'path': 'versions.txt', 'content': 'updated\n'}).json()
    client.post('/api/desktop/reviews/'+saved['id']+'/accept').raise_for_status()
    history = client.get('/api/desktop/versions?path=versions.txt').json()
    assert len(history['versions']) == 2
    assert all('content' not in item for item in history['versions'])
    original = history['versions'][-1]['id']
    compare = client.get('/api/desktop/versions/'+original+'/compare').json()
    assert '-updated' in compare['diff'] and '+original' in compare['diff']
    assert target.read_bytes() == b'updated\n'
    assert client.post('/api/desktop/versions/'+original+'/review', json={}).status_code == 400
    review = client.post('/api/desktop/versions/'+original+'/review', json={'expected_hash': compare['expected_hash']}).json()
    target.write_text('external change')
    assert client.post('/api/desktop/reviews/'+review['id']+'/accept').status_code == 409
    assert client.post('/api/desktop/versions/'+original+'/review', json={'expected_hash': compare['expected_hash']}).status_code == 409
    current = client.get('/api/desktop/versions/'+original+'/compare').json()
    review = client.post('/api/desktop/versions/'+original+'/review', json={'expected_hash': current['expected_hash']}).json()
    client.post('/api/desktop/reviews/'+review['id']+'/accept').raise_for_status()
    assert target.read_bytes() == b'original\r\n'
    assert client.get('/api/desktop/versions?path=versions.txt').json()['versions'][0]['source'] == 'restored'


def test_history_is_bounded_private_and_survives_runtime_reopening(desktop):
    client, runtime, root = desktop
    for number in range(23):
        review = runtime.prepare_review({'path': 'history.txt', 'content': str(number)})
        runtime.accept_review(review['id'])
    history = runtime.file_versions('history.txt')
    assert len(history['versions']) == 20
    from pantheon.desktop.runtime import DesktopRuntime
    reopened = DesktopRuntime(runtime.services, runtime.conversations, root, runtime.ask, runtime.request_type, runtime.resolve_path)
    assert reopened.file_versions('history.txt') == history
    assert client.get('/api/desktop/versions?path=.env').status_code == 403
    assert client.get('/api/desktop/versions?path=../outside').status_code in {400, 403}
    assert client.get('/api/desktop/versions/missing/compare').status_code == 404


def test_desktop_iris_generates_one_retrievable_image(desktop, monkeypatch):
    client, runtime, root = desktop
    calls = []

    def generate(prompt, size):
        calls.append(prompt)
        return runtime.services.media._store('iris.png', b'fixture-image', 'image/png', output=True)

    monkeypatch.setattr(runtime.services.media, 'generate_image', generate)
    session = make_session(client)
    url = '/api/desktop/sessions/' + session['id']
    changed = client.patch(url, json={'expected_version': 0, 'mode': 'role:iris'}).json()
    response = client.post(url + '/runs', json={'expected_version': changed['desktop_version'],
                           'prompt': 'a lake at dawn', 'request_id': 'iris-unique-123'})
    assert response.status_code == 200, response.text
    run_id = response.json()['id']
    # Poll on the desktop API's event loop. A direct DB read from the test
    # thread can see completion before the reply has been written to the session.
    for _ in range(200):
        run = client.get(f'/api/desktop/runs/{run_id}/events').raise_for_status().json()['run']
        if run['status'] not in ('running', 'queued'):
            break
        time.sleep(.01)
    assert run['status'] == 'completed', run
    assert calls == ['a lake at dawn']
    reply = client.get(url).raise_for_status().json()['messages'][-1]
    assert reply['role'] == 'assistant' and reply['runId'] == run_id
    text = reply['text']
    assert text.startswith('![Generated image]')
    assert client.get(text.split('(')[1].split(')')[0]).content == b'fixture-image'


def test_completion_consent_is_bound_to_conversation_and_model(desktop):
    from types import SimpleNamespace

    client, runtime, _ = desktop
    one, other = make_session(client), make_session(client)
    calls = []
    provider = SimpleNamespace(provider_name="test", base_url="https://user:secret@provider.test/v1",
                               complete=lambda **kw: calls.append(kw) or "继续检查测试。\nIgnored")
    planner = SimpleNamespace(llm_client=provider, hermes_model="draft-1")
    runtime.snapshot = lambda _: SimpleNamespace(router=planner)
    runtime.mutate(one["id"], lambda s: s["messages"].extend(
        [{"role": "user", "text": f"turn-{n}"} for n in range(6)]
    ))
    path = f"/api/desktop/sessions/{one['id']}/completion"
    info = client.get(path).json()
    assert info["host"] == "provider.test" and "secret" not in str(info)
    req = {"draft": "继续", "selection": info["selection"]}
    assert client.post(path.replace(one["id"], other["id"]), json=req).status_code == 409
    assert client.post(path, json={"draft": "继续"}).status_code == 409
    assert client.post(path, json={**req, "draft": "x" * 1501}).status_code == 400
    assert not calls
    assert client.post(path, json=req).json() == {"suffix": "检查测试。"}
    assert len(calls) == 1 and calls[0]["max_tokens"] == 128
    payload = json.loads(calls[0]["messages"][0]["content"])
    assert [m["text"] for m in payload["conversation"]] == [f"turn-{n}" for n in range(2, 6)]
    assert runtime.runs() == [] and runtime.session(one["id"])["draft"] == ""
    planner.hermes_model = "draft-2"
    assert client.post(path, json=req).status_code == 409
    assert len(calls) == 1
    client.headers.pop("x-pantheon-desktop-token")
    assert client.post(path, json=req).status_code == 401


@pytest.mark.parametrize(("provider", "model", "effort", "expected"), [
    ("openai", "gpt-5.5", "high", {"reasoning": {"effort": "high"}}),
    ("gemini", "gemini", "low", {"reasoning_effort": "low"}),
    ("deepseek", "deepseek-flash", "off", {"extra_body": {"thinking": {"type": "disabled"}}}),
    ("deepseek", "deepseek-v4-pro", "high",
     {"extra_body": {"thinking": {"type": "enabled"}}, "reasoning_effort": "high"}),
    ("ollama", "other", "medium", {}),
])
def test_effort_stays_with_one_desktop_snapshot(provider, model, effort, expected):
    from types import SimpleNamespace

    from pantheon.desktop.composer import configure_effort

    original = SimpleNamespace(provider_name=provider, complete=lambda **kw: kw,
                               _uses_responses_api=lambda m: provider == "openai")
    router = SimpleNamespace(llm_client=original)
    worker = SimpleNamespace(llm_client=original)
    configure_effort(SimpleNamespace(router=router, roles={"athena": worker}), effort)
    for owner in (router, worker):
        result = owner.llm_client.complete([], model=model, system="Output JSON")
        assert result.pop("system").startswith("Output JSON")
        assert result == {"messages": [], "model": model, **expected}
    assert original.complete(messages=[]) == {"messages": []}


def test_run_validates_and_forwards_thinking(desktop):
    client, runtime, _ = desktop
    session = make_session(client)
    seen = threading.Event()

    async def ask(req, *, effort):
        assert effort == "high" and req.task == "Review changes"
        seen.set()
        return StreamingResponse(iter(['event: done\ndata: {"success":true,"content":"Reviewed"}\n\n']))

    runtime.ask = ask
    path = f"/api/desktop/sessions/{session['id']}/runs"
    body = {"prompt": "Review changes", "request_id": "thinking-test", "expected_version": 0}
    assert client.post(path, json={**body, "effort": []}).status_code == 400
    assert client.post(path, json={**body, "effort": "custom"}).status_code == 400
    response = client.post(path, json={**body, "effort": "high"})
    assert response.json()["data"]["effort"] == "high"
    assert seen.wait(3)
