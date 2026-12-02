import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import ast

from hypothesis import given, strategies as st
import yaml


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/ntalab'
SKILLS = sorted((PLUGIN / 'skills').glob('*/SKILL.md'))
ACTIVE_MARKDOWN = SKILLS + list((PLUGIN / 'skills').glob('*/templates/*.md'))


@given(st.sampled_from(SKILLS))
def test_every_skill_has_parseable_frontmatter_and_matching_name(path):
    frontmatter = path.read_text().split('---', 2)[1]
    data = yaml.safe_load(frontmatter)
    assert data['name'] == path.parent.name
    assert isinstance(data['description'], str)
    if data['name'] == 'setup':
        assert data['disable-model-invocation'] is True


@given(st.sampled_from(ACTIVE_MARKDOWN))
def test_plugin_commands_use_the_declared_namespace(path):
    commands = re.findall(r'/([a-z][a-z0-9-]*):([a-z][a-z0-9-]*)', path.read_text())
    for namespace, skill in commands:
        assert namespace in {'ntalab', 'pstack', 'finolabs-vibecode', 'mattpocock-skills'}
        if namespace == 'ntalab':
            assert (PLUGIN / 'skills' / skill / 'SKILL.md').is_file()


@given(st.sampled_from(SKILLS))
def test_configuration_placeholders_are_declared(path):
    manifest = json.loads((PLUGIN / '.claude-plugin/plugin.json').read_text())
    for key in re.findall(r'\$\{user_config\.([a-z_]+)\}', path.read_text()):
        assert key in manifest['userConfig']


def test_catalog_and_manifest_describe_the_same_plugin():
    manifest = json.loads((PLUGIN / '.claude-plugin/plugin.json').read_text())
    catalog = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text())
    entry = catalog['plugins'][0]
    assert entry['description'] == manifest['description']
    assert entry['name'] == manifest['name'] == catalog['name'] == 'ntalab'
    assert ROOT / entry['source'] == PLUGIN


@given(st.sampled_from(ACTIVE_MARKDOWN))
def test_local_markdown_links_resolve_from_their_owner(path):
    for target in re.findall(r'\]\(([^)]+)\)', path.read_text()):
        if ':' not in target and '<' not in target and not target.startswith('#'):
            assert (path.parent / target.split('#')[0]).exists(), (path, target)


@given(st.sampled_from(['setup-machine.sh', 'init-project.sh', 'install.sh', 'update-vendor.sh']))
def test_retired_installers_cannot_reintroduce_configuration_mutations(name):
    # Marketplace switching, update ordering, Windows fallback and remote-token
    # bugs belonged to installers removed in 0.6. Test the current retirement boundary.
    assert not list(PLUGIN.rglob(name))
    assert not (ROOT / 'scripts' / name).exists()
    setup = (PLUGIN / 'skills/setup/SKILL.md').read_text()
    assert '**Không cài hay gỡ plugin.**' in setup
    assert not (ROOT / 'vendor').exists()


@given(st.sampled_from(['chốt có làm', 'duyệt spec', 'chốt thiết kế']))
def test_required_gates_have_an_enabled_stage_in_the_actual_flow_table(gate):
    flow = (PLUGIN / 'skills/flow/SKILL.md').read_text()
    mapping = dict(re.findall(r'^\s*\| (chốt có làm|duyệt spec|chốt thiết kế) \| `([^`]+)` \|', flow, re.M))
    assert mapping[gate] in {'why', 'multi', 'cross'}
    assert 'công tắc bị luật khóa bật vẫn chạy' in flow


def test_spec_is_conditional_and_plan_is_a_real_file_contract():
    flow = (PLUGIN / 'skills/flow/SKILL.md').read_text()
    check = (PLUGIN / 'skills/spec-check/SKILL.md').read_text()
    assert 'Khi đã có spec: load `ntalab:spec-check`' in flow
    assert 'không bịa đường dẫn spec' in flow
    assert 'Chưa có spec thì trả "không áp dụng"' in check
    assert 'plan.md' in flow and 'phase-01-<slug>.md' in flow


def test_rule_creation_and_editing_have_one_owner_and_no_self_approval():
    flow = (PLUGIN / 'skills/flow/SKILL.md').read_text()
    setup = (PLUGIN / 'skills/setup/SKILL.md').read_text()
    assert '**Tạo lần đầu**: chỉ qua `/ntalab:setup`' in flow
    assert '**Sửa luật đã có**: agent chỉ sửa khi người làm yêu cầu' in flow
    assert 'changeset_submit' in flow and 'base_revision' in flow
    assert 'Agent không bao giờ tự duyệt changeset' in flow
    assert 'theo "Tạo lần đầu"' in setup and 'theo "Sửa luật đã có"' in setup


def test_github_only_gate_and_user_invocation_limits_remain_explicit():
    flow = (PLUGIN / 'skills/flow/SKILL.md').read_text()
    assert 'chỉ pull request GitHub' in flow
    assert 'Repo trên GitLab hay forge khác' in flow
    assert 'Skill chỉ người gõ được' in flow
    assert 'Không merge thay người làm' in flow
    assert 'Không giả lập skill đó' in flow


@given(st.sampled_from(['alpha', 'with space', 'tiếng-việt']))
def test_installed_plugin_contains_every_runtime_script_it_references(directory):
    with tempfile.TemporaryDirectory() as temp:
        installed = Path(temp) / directory
        shutil.copytree(PLUGIN, installed)
        flow = (installed / 'skills/flow/SKILL.md').read_text()
        scripts = set(re.findall(r'\$\{CLAUDE_PLUGIN_ROOT\}/(scripts/[\w.-]+)', flow))
        assert scripts
        for script in scripts:
            assert (installed / script).is_file()
        result = subprocess.run([sys.executable, str(installed / 'scripts/document-store.py'),
                                 'workspace-key', str(installed)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)['workspace_key'].startswith('ws-')


@given(st.sampled_from(list(PLUGIN.rglob('*.py')) + ACTIVE_MARKDOWN))
def test_owned_sources_keep_lf_line_endings(path):
    assert b'\r\n' not in path.read_bytes()
    assert 'eol=lf' in (ROOT / '.gitattributes').read_text()


def test_private_settings_are_not_published():
    assert '.claude/settings.json' in (ROOT / '.gitignore').read_text().splitlines()
    assert not subprocess.check_output(['git', 'ls-files', '.claude/settings.json'], cwd=ROOT, text=True).strip()


def test_snapshot_and_workspace_isolation_are_not_confused():
    flow = (PLUGIN / 'skills/flow/SKILL.md').read_text()
    assert 'không phải snapshot working tree hay backup dữ liệu' in flow
    assert 'giữ thay đổi chưa commit' in flow.lower()
    assert 'bằng đường dẫn tuyệt đối' in flow


def test_local_backend_and_companions_are_optional():
    manifest = json.loads((PLUGIN / '.claude-plugin/plugin.json').read_text())
    assert manifest['userConfig']['docs_backend']['default'] == 'local'
    assert set(manifest['userConfig']['docs_backend']['options']) == {'local', 'orrery'}
    assert '**Bộ đồng hành là tuỳ chọn.**' in (PLUGIN / 'skills/flow/SKILL.md').read_text()


def test_history_inventory_points_to_executable_checks():
    tests = set()
    for file in (ROOT / 'tests').glob('test-*.py'):
        tests.update(node.name for node in ast.walk(ast.parse(file.read_text())) if isinstance(node, ast.FunctionDef))
    records = json.loads((ROOT / 'tests/history-regressions.json').read_text())
    assert records and len({r['bug'] for r in records}) == len(records)
    for record in records:
        assert record['check'] in tests
        assert record['status'] in {'active', 'retired-boundary'}
        assert record['evidence']


@given(st.sampled_from(list((ROOT / 'docs').glob('*.md')) + [ROOT / 'README.md', ROOT / 'CLAUDE.md']))
def test_maintainer_document_links_resolve(path):
    for target in re.findall(r'\]\(([^)]+)\)', path.read_text()):
        if ':' not in target and '<' not in target and not target.startswith('#'):
            assert (path.parent / target.split('#')[0]).exists(), (path, target)
