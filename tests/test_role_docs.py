"""Keep the public roster in sync with the built-in roles."""

import re
from pathlib import Path
from xml.etree import ElementTree

import pytest

from pantheon.roles import register_default_roles

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('filename', ['README.md', 'README.zh-CN.md'])
def test_role_gallery_matches_builtin_roles(filename):
    runtime_roles = ['hermes', *register_default_roles()]
    documented_roles = runtime_roles
    assert len(documented_roles) == 8
    readme = (ROOT / filename).read_text(encoding='utf-8')
    guide = (ROOT / 'docs/roles/README.md').read_text(encoding='utf-8')
    for name in documented_roles:
        path = f'docs/roles/{name}.md'
        assert f']({path})' in readme
        assert f']({name}.md)' in guide
        assert (ROOT / path).is_file()

    posters = re.findall(r'<img src="(docs/images/posters/[^"]+)"', readme)
    portraits = [path for path in posters if Path(path).stem != 'pantheon']
    assert sorted(Path(p).stem.removesuffix('-poster') for p in portraits) == sorted(documented_roles)
    for path in posters:
        assert f'href="{path}"' in readme
        data = (ROOT / path).read_bytes()
        assert data[:4] == b'RIFF' and data[8:12] == b'WEBP'
        assert len(data) == int.from_bytes(data[4:8], 'little') + 8


def test_cli_roster_shows_all_specialists():
    roster = ElementTree.parse(ROOT / 'docs/images/pantheon-cli.svg')
    visible = ''.join(roster.getroot().itertext())
    for name in register_default_roles():
        assert name.title() in visible


def test_new_roles_are_documented_and_selectable():
    for name in ('mnemosyne', 'themis'):
        for filename in ('README.md', 'README.zh-CN.md', 'docs/roles/README.md',
                         f'docs/roles/{name}.md', 'docs/cli.md', 'docs/cli.zh-CN.md',
                         'docs/web.md', 'docs/web.zh-CN.md', 'docs/desktop.md', 'docs/desktop.zh-CN.md'):
            text = (ROOT / filename).read_text()
            assert f'/{name}' in text
            assert not re.search(r'not yet a registered|does \*\*not\*\* register|尚未注册|当前运行时注册上表六位', text)
        for avatar in (f'web/static/avatars/{name}.png', f'desktop/static/role-{name}.png'):
            assert (ROOT / 'pantheon' / avatar).read_bytes().startswith(b'\x89PNG')
