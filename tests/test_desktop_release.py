import importlib.util
import json
import plistlib
from pathlib import Path

import pytest

from scripts.desktop import verify_mac

source = Path(__file__).parents[1]/'.github/scripts/publish_desktop.py'
spec = importlib.util.spec_from_file_location('publish_desktop', source)
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


@pytest.fixture
def artifacts(tmp_path):
    root = tmp_path/'artifacts'
    version = '0.5.0-beta.17'
    for name, platform, files in [
        ('macOS-ARM64', 'darwin', ['mac-arm64.dmg', 'mac-arm64.zip']),
        ('Windows-X64', 'win32', ['win-x64.exe']),
        ('Linux-X64', 'linux', ['linux-x86_64.AppImage', 'linux-amd64.deb']),
    ]:
        directory = root/('pantheon-desktop-'+name)
        (directory/'desktop').mkdir(parents=True)
        (directory/'desktop-evidence').mkdir()
        (directory/'desktop-evidence/packaged-suites.json').write_text(json.dumps({
            'platform': platform, 'passed': True, 'results': [{'suite': suite, 'passed': True, 'exit_code': 0}
            for suite in ['native-smoke', 'provider-ui-smoke', 'toolbar-ui-smoke', 'system-ui-smoke']]}))
        for name in files:
            (directory/'desktop'/('Pantheon-'+version+'-'+name)).write_bytes(b'x'*(1024*1024+1))
        if platform == 'darwin':
            (directory/'desktop-evidence/mac-verification.json').write_text(json.dumps({
                'signing': 'ad-hoc', 'strict': True, 'cdhash': 'a'*40,
                'developer_id': False, 'notarized': False, 'gatekeeper': None,
                'sha256': {file.name: publisher.file_hash(file) for file in (directory/'desktop').iterdir()},
            }))
    return root


def test_release_requires_every_platform_and_writes_exact_installer_checksums(artifacts, tmp_path):
    hashes, reports = publisher.prepare_artifacts(artifacts, tmp_path/'output', '0.5.0-beta.17')
    assert len(hashes) == 5 and len(reports) == 3
    assert len((tmp_path/'output/SHA256SUMS.txt').read_text().splitlines()) == 5


def test_a_false_overall_pass_cannot_hide_a_failed_or_missing_packaged_suite(artifacts, tmp_path):
    report = artifacts/'pantheon-desktop-Windows-X64/desktop-evidence/packaged-suites.json'
    value = json.loads(report.read_text())
    value['results'][0]['exit_code'] = 1
    report.write_text(json.dumps(value))
    with pytest.raises(ValueError, match='suites must pass'):
        publisher.prepare_artifacts(artifacts, tmp_path/'output', '0.5.0-beta.17')


def test_mismatched_package_version_never_publishes_another_versions_assets(artifacts, tmp_path):
    with pytest.raises(ValueError, match='Missing or invalid installer'):
        publisher.prepare_artifacts(artifacts, tmp_path/'output', '0.5.0-beta.18')


def test_publisher_requires_the_extra_suites_declared_by_the_tested_source(artifacts, tmp_path):
    required = {'native-smoke', 'provider-ui-smoke', 'toolbar-ui-smoke', 'system-ui-smoke', 'productivity-ui-smoke', 'sync-ui-smoke', 'operations-ui-smoke'}
    with pytest.raises(ValueError, match='suites must pass'):
        publisher.prepare_artifacts(artifacts, tmp_path/'output', '0.5.0-beta.17', required)


@pytest.mark.parametrize('problem', ['missing', 'developer_id', 'notarized', 'gatekeeper', 'strict', 'signing', 'dmg', 'zip'])
def test_mac_release_requires_verified_final_installers(artifacts, tmp_path, problem):
    mac = artifacts / 'pantheon-desktop-macOS-ARM64'
    path = mac / 'desktop-evidence/mac-verification.json'
    if problem == 'missing':
        path.unlink()
    elif problem in ('dmg', 'zip'):
        with next((mac / 'desktop').glob('*.' + problem)).open('ab') as stream:
            stream.write(b'changed after verification')
    else:
        data = json.loads(path.read_text())
        data[problem] = False if problem == 'strict' else True
        path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='macOS distribution evidence'):
        publisher.prepare_artifacts(artifacts, tmp_path / 'output', '0.5.0-beta.17')


def test_release_only_accepts_main_dispatch_at_exact_commit():
    repo = 'RyosukeSAMA/github-ai'
    target = 'a' * 40
    run = {
        'status': 'completed', 'conclusion': 'success', 'event': 'workflow_dispatch',
        'head_branch': 'main', 'head_sha': target, 'path': '.github/workflows/desktop.yml',
        'head_repository': {'full_name': repo},
    }
    publisher.require_signed_run(run, repo, target)
    for change in [{'event': 'pull_request'}, {'head_branch': 'dev'}, {'head_sha': 'b' * 40},
                   {'head_repository': {'full_name': 'some/fork'}}]:
        with pytest.raises(ValueError, match='main'):
            publisher.require_signed_run(run | change, repo, target)


def test_mac_verification_rejects_local_or_wrong_team_signatures(tmp_path, monkeypatch):
    app = tmp_path / 'Pantheon.app'
    (app / 'Contents').mkdir(parents=True)
    (app / 'Contents/Info.plist').write_bytes(plistlib.dumps({
        'CFBundleIdentifier': 'ai.pantheon.desktop', 'CFBundleShortVersionString': '1.2.3',
    }))
    calls = []
    details = 'Identifier=ai.pantheon.desktop\nCDHash=' + '1' * 40 + '\n'

    def run(*args):
        calls.append(args)
        return details

    monkeypatch.setattr(verify_mac, 'run', run)
    with pytest.raises(ValueError, match='Developer ID'):
        verify_mac.check_bundle(app, '1.2.3', 'A123456789')
    details += 'TeamIdentifier=A123456789\nAuthority=Developer ID Application: Test\n'
    with pytest.raises(ValueError, match='Developer ID'):
        verify_mac.check_bundle(app, '1.2.3', 'B123456789')
    assert verify_mac.check_bundle(app, '1.2.3', 'A123456789') == '1' * 40
    assert ('codesign', '--verify', '--deep', '--strict', app) in calls
    assert ('xcrun', 'stapler', 'validate', app) in calls
    assert ('spctl', '--assess', '--type', 'execute', app) in calls


def test_mac_verification_detaches_image_when_bundle_fails(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(verify_mac, 'run', lambda *args: calls.append(args))

    def reject(app):
        raise ValueError('broken signature')

    with pytest.raises(ValueError, match='broken signature'):
        verify_mac.check_contents(tmp_path / 'test.dmg', tmp_path / 'test.zip', reject)
    assert calls[0][:4] == ('hdiutil', 'attach', '-readonly', '-nobrowse')
    assert calls[1] == ('hdiutil', 'detach', calls[0][-2])


def test_signing_modes_cannot_be_interchanged(artifacts, tmp_path):
    path = artifacts / 'pantheon-desktop-macOS-ARM64/desktop-evidence/mac-verification.json'
    with pytest.raises(ValueError, match='macOS distribution evidence'):
        publisher.prepare_artifacts(artifacts, tmp_path / 'out', '0.5.0-beta.17', mac_signing='developer-id')
    evidence = json.loads(path.read_text())
    evidence.update(signing='developer-id', developer_id=True, notarized=True, gatekeeper=True)
    path.write_text(json.dumps(evidence))
    publisher.prepare_artifacts(artifacts, tmp_path / 'out', '0.5.0-beta.17', mac_signing='developer-id')
    with pytest.raises(ValueError, match='macOS distribution evidence'):
        publisher.prepare_artifacts(artifacts, tmp_path / 'out', '0.5.0-beta.17', mac_signing='ad-hoc')
    evidence['notarized'] = False
    path.write_text(json.dumps(evidence))
    with pytest.raises(ValueError, match='macOS distribution evidence'):
        publisher.prepare_artifacts(artifacts, tmp_path / 'out', '0.5.0-beta.17', mac_signing='developer-id')


def test_ad_hoc_requires_a_complete_app_seal_and_no_apple_credentials(tmp_path, monkeypatch):
    contents = tmp_path / 'Contents'
    contents.mkdir()
    (contents / 'Info.plist').write_bytes(plistlib.dumps({
        'CFBundleIdentifier': 'ai.pantheon.desktop', 'CFBundleShortVersionString': '1.2.3',
    }))
    details = 'Identifier=ai.pantheon.desktop\nCDHash=' + 'b' * 40 + '\nSignature=adhoc\n'

    def run(*args):
        assert args[0] == 'codesign'
        return details

    monkeypatch.setattr(verify_mac, 'run', run)
    with pytest.raises(ValueError, match='complete ad-hoc'):
        verify_mac.check_bundle(tmp_path, '1.2.3')
    (contents / '_CodeSignature').mkdir()
    (contents / '_CodeSignature/CodeResources').write_bytes(b'seal')
    assert verify_mac.check_bundle(tmp_path, '1.2.3') == 'b' * 40
    details += 'flags=0x20002(adhoc,linker-signed)'
    with pytest.raises(ValueError, match='complete ad-hoc'):
        verify_mac.check_bundle(tmp_path, '1.2.3')
