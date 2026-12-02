import json
import shutil
import subprocess

import pytest


pytestmark = pytest.mark.skipif(shutil.which('ak') is None, reason='AgentKit CLI is not installed')


def run(*args, cwd):
    return subprocess.run(['ak', 'plan', *args, '--json'], cwd=cwd, capture_output=True, text=True)


def test_real_agentkit_reads_files_and_pins_only_inside_worktree(tmp_path):
    repo = tmp_path / 'repo with spaces'
    repo.mkdir()
    subprocess.run(['git', 'init', '-q', str(repo)], check=True, capture_output=True)
    plan = repo / 'plans/261201-storage'
    plan.mkdir(parents=True)
    (plan / 'plan.md').write_text('---\ntitle: Kế hoạch kiểm chứng\nstatus: in-progress\n---\n# Plan\n', encoding='utf-8')
    phase = plan / 'phase-01-storage.md'
    phase.write_text('---\nphase: 1\ntitle: Lưu trữ\n---\n- [x] Read\n- [ ] Publish\n', encoding='utf-8')
    (plan / 'spec.md').write_text('# User requirements\n', encoding='utf-8')
    (plan / 'flow.md').write_text('# Gate receipt\n', encoding='utf-8')
    valid = run('validate', str(plan), cwd=repo)
    assert valid.returncode == 0, valid.stderr + valid.stdout
    assert json.loads(valid.stdout)['data']['valid'] is True
    parsed = run('parse', str(plan), cwd=repo)
    assert parsed.returncode == 0, parsed.stderr + parsed.stdout
    data = json.loads(parsed.stdout)['data']
    assert data['title'] == 'Kế hoạch kiểm chứng'
    assert data['total_tasks'] == 2 and data['done_tasks'] == 1
    assert data['phases_total'] == 1
    pinned = run('use', str(plan), cwd=repo)
    assert pinned.returncode == 0, pinned.stderr + pinned.stdout
    # Read the updated files again, not a cached task count.
    phase.write_text(phase.read_text().replace('- [ ] Publish', '- [x] Publish'), encoding='utf-8')
    parsed = run('parse', str(plan), cwd=repo)
    assert json.loads(parsed.stdout)['data']['done_tasks'] == 2
    outside = tmp_path / 'outside-plan'
    shutil.copytree(plan, outside)
    refused = run('use', str(outside), cwd=repo)
    assert refused.returncode == 1
    (repo / 'linked-plan').symlink_to(outside, target_is_directory=True)
    refused = run('use', str(repo / 'linked-plan'), cwd=repo)
    assert refused.returncode == 1


def test_real_agentkit_rejects_duplicate_phase_ordinals(tmp_path):
    plan = tmp_path / 'plan'
    plan.mkdir()
    (plan / 'plan.md').write_text('---\ntitle: Duplicate phases\n---\n')
    (plan / 'phase-01-one.md').write_text('- [ ] First\n')
    (plan / 'phase-1-two.md').write_text('- [ ] Second\n')
    result = run('validate', str(plan), cwd=tmp_path)
    assert result.returncode == 3
    assert json.loads(result.stdout)['data']['valid'] is False
