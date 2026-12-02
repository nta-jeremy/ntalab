import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest
from hypothesis import given, settings, strategies as st


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'plugins/ntalab/scripts/document-store.py'
spec = importlib.util.spec_from_file_location('document_store', SCRIPT)
store = importlib.util.module_from_spec(spec)
spec.loader.exec_module(store)

TEXT = st.text(alphabet=st.characters(blacklist_categories=('Cs',)), max_size=150)


def note(content, revision=1, note_id='note-1'):
    return {'id': note_id, 'revision_no': revision, 'content': content,
            'space': 'team', 'path': 'ntalab/ws/api/features/demo', 'name': 'plan.md'}


def baseline(content, revision=1):
    return {'note_id': 'note-1', 'revision': revision, 'local': content, 'remote': content}


@given(TEXT, TEXT, TEXT)
def test_conflicting_edits_are_never_written(original, local, remote):
    if original != local and original != remote and local != remote:
        assert store.decide(baseline(original), local, note(remote, 2)) == 'conflict'


@given(TEXT)
def test_identical_content_converges_without_a_write(content):
    assert store.decide(None, content, note(content)) == 'adopt'
    assert store.decide(baseline(content), content, note(content)) == 'noop'


@given(TEXT, st.integers(min_value=2, max_value=100000))
def test_revision_advance_does_not_require_content_change(content, revision):
    assert store.decide(baseline(content), content, note(content, revision)) == 'adopt'


@given(TEXT, TEXT)
def test_deleted_or_inaccessible_bound_note_is_not_recreated(original, local):
    assert store.decide(baseline(original), local, {'status': 'missing'}) == 'remote-missing'
    assert store.decide(baseline(original), local, {'status': 'offline'}) == 'offline'


@given(TEXT, TEXT, st.integers(min_value=2, max_value=10000))
def test_old_revisions_and_replaced_note_identity_are_blocked(original, local, revision):
    assert store.decide(baseline(original, revision), local, note(original, revision - 1)) == 'stale'
    assert store.decide(baseline(original), local, note(original, 2, 'replacement')) == 'identity-conflict'


@given(TEXT, TEXT)
def test_side_specific_baselines_tolerate_server_frontmatter(local, remote):
    base = {'note_id': 'note-1', 'revision': 1, 'local': local, 'remote': remote}
    assert store.decide(base, local, note(remote)) == 'noop'


@given(TEXT)
def test_offline_never_means_absent(content):
    assert store.decide(None, content, {'status': 'offline'}) == 'offline'
    assert store.decide(None, content, {'status': 'missing'}) == 'create'


def partitions(length):
    if length == 0:
        yield ()
        return
    for tail in partitions(length - 1):
        for value in range(max(tail, default=-1) + 2):
            yield tail + (value,)


def test_all_content_equality_classes_preserve_one_sided_write_safety():
    # All equality partitions of base-local, base-remote, current-local, current-remote.
    # The production decision function observes only equality and revision ordering.
    cases = 0
    for values in partitions(4):
        old_local, old_remote, local, remote = map(str, values)
        for ordering in (1, 2, 3):
            base = {'note_id': 'note-1', 'revision': 2, 'local': old_local, 'remote': old_remote}
            action = store.decide(base, local, note(remote, ordering))
            if action == 'push':
                assert remote == old_remote and ordering >= 2
            if action == 'pull':
                assert local == old_local and ordering >= 2
            if ordering < 2:
                assert action == 'stale'
            cases += 1
    assert cases == 45


@given(st.lists(st.sampled_from(['plan.md', 'phase-01-start.md', 'issues/01-task.md']), min_size=1), TEXT)
def test_utf8_json_round_trip_including_bom(paths, content):
    # The JSON loader is also used for real MCP responses and checkpoint files.
    encoded = ('\ufeff' + json.dumps({'paths': paths, 'content': content}, ensure_ascii=False)).encode('utf-8')
    assert store.decode_json(encoded) == {'paths': paths, 'content': content}


@given(st.sampled_from(['../x.md', '/x.md', 'a/../../x.md', 'a\\x.md', './x.md', 'a//x.md',
                        '.ntalab-sync.json', 'plan.md/../x.md', 'C:/x.md', 'x\x00.md']))
def test_document_paths_cannot_escape_or_address_state(path):
    with pytest.raises(store.StoreError):
        store.relative_path(path)


@given(st.text(alphabet='abcdefghijklmnopqrstuvwxyz0123456789-', min_size=1, max_size=20))
def test_safe_paths_round_trip_without_shell_interpolation(segment):
    relative = f'issues/{segment}.md'
    assert store.relative_path(relative).as_posix() == relative
    assert store.target('ntalab/ws/api/features/demo', relative) == (
        f'ntalab/ws/api/features/demo/issues', f'{segment}.md')


@given(st.text(alphabet='abcdefghijklmnopqrstuvwxyz0123456789-', min_size=1, max_size=20))
def test_distinct_workspaces_with_same_repo_name_have_distinct_namespace(segment):
    assert store.workspace_key(f'/workspace-a/{segment}') != store.workspace_key(f'/workspace-b/{segment}')


def test_ack_preserves_an_edit_made_while_mcp_request_was_in_flight(tmp_path):
    path = tmp_path / 'plan.md'
    path.write_text('draft', encoding='utf-8')
    prepared = store.sync(tmp_path, 'plan.md', {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    path.write_text('new edit', encoding='utf-8')
    store.ack(tmp_path, 'plan.md', prepared['token'], note('---\nid: note-1\n---\ndraft'))
    assert path.read_text() == 'new edit'
    next_step = store.sync(tmp_path, 'plan.md', note('---\nid: note-1\n---\ndraft'), 'team', 'ntalab/ws/api/features/demo')
    assert next_step['action'] == 'push'
    assert next_step['request']['args']['content'] == 'new edit'


def test_failed_or_duplicate_ack_does_not_advance_checkpoint(tmp_path):
    (tmp_path / 'plan.md').write_text('draft')
    prepared = store.sync(tmp_path, 'plan.md', {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    before = (tmp_path / '.ntalab-sync.json').read_bytes()
    with pytest.raises(store.StoreError):
        store.ack(tmp_path, 'plan.md', prepared['token'], {'status': 'offline'})
    assert (tmp_path / '.ntalab-sync.json').read_bytes() == before
    store.ack(tmp_path, 'plan.md', prepared['token'], note('draft'))
    after = (tmp_path / '.ntalab-sync.json').read_bytes()
    with pytest.raises(store.StoreError):
        store.ack(tmp_path, 'plan.md', prepared['token'], note('draft'))
    assert (tmp_path / '.ntalab-sync.json').read_bytes() == after


def test_pull_conflict_and_pending_are_recoverable(tmp_path):
    assert store.sync(tmp_path, 'plan.md', note('original'), 'team', 'ntalab/ws/api/features/demo')['action'] == 'pull'
    (tmp_path / 'plan.md').write_text('local edit')
    assert store.sync(tmp_path, 'plan.md', note('remote edit', 2), 'team', 'ntalab/ws/api/features/demo')['action'] == 'conflict'
    assert (tmp_path / 'plan.md').read_text() == 'local edit'
    prepared = store.sync(tmp_path, 'plan.md', note('original'), 'team', 'ntalab/ws/api/features/demo')
    assert prepared['request']['args']['base_revision'] == 1
    assert store.sync(tmp_path, 'plan.md', note('original'), 'team', 'ntalab/ws/api/features/demo')['action'] == 'pending'
    store.cancel(tmp_path, 'plan.md', prepared['token'])
    assert (tmp_path / 'plan.md').read_text() == 'local edit'


def test_target_rebinding_and_symlinks_are_refused(tmp_path):
    store.sync(tmp_path, 'plan.md', note('original'), 'team', 'ntalab/ws/api/features/demo')
    with pytest.raises(store.StoreError):
        store.sync(tmp_path, 'plan.md', note('original'), 'another-space', 'ntalab/ws/api/features/demo')
    outside = tmp_path / 'outside'
    outside.mkdir()
    (tmp_path / 'linked').symlink_to(outside, target_is_directory=True)
    with pytest.raises(store.StoreError):
        store.sync(tmp_path, 'linked/plan.md', note('secret'), 'team', 'ntalab/ws/api/features/demo')
    assert not (outside / 'plan.md').exists()


def test_decision_log_cannot_rewrite_an_acknowledged_entry(tmp_path):
    old = note('D-001: approved')
    old['name'] = 'decisions.md'
    store.sync(tmp_path, 'decisions.md', old, 'team', 'ntalab/ws/api/features/demo')
    (tmp_path / 'decisions.md').write_text('D-001: secretly replaced')
    assert store.sync(tmp_path, 'decisions.md', old, 'team', 'ntalab/ws/api/features/demo')['action'] == 'append-conflict'


@given(TEXT, TEXT)
def test_empty_and_missing_are_different(content, suffix):
    assert store.decide(None, '', {'status': 'missing'}) == 'create'
    assert store.decide(None, None, {'status': 'missing'}) == 'noop'
    if suffix:
        assert store.decide(baseline(content), content + suffix, note(content)) == 'push'


def test_workspace_key_cli_returns_json():
    result = subprocess.run([sys.executable, str(SCRIPT), 'workspace-key', str(ROOT)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)['workspace_key'] == store.workspace_key(ROOT)


@pytest.mark.parametrize('relative', ['rules.md', 'GLOSSARY.md', 'adr/0001-design.md', 'context/rules.md'])
def test_shared_governance_documents_cannot_bypass_changeset_policy(tmp_path, relative):
    with pytest.raises(store.StoreError):
        store.sync(tmp_path, relative, {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    assert not (tmp_path / '.ntalab-sync.json').exists()


@pytest.mark.parametrize('remote', [[], None, {'id': 'x', 'revision_no': True, 'content': 'x'},
                                  {'id': 'x', 'revision_no': 1, 'budget': {'fits': False}}])
def test_partial_or_invalid_mcp_responses_are_not_notes(remote):
    with pytest.raises(store.StoreError):
        store.decide(None, 'x', remote)


@given(TEXT, TEXT)
def test_same_revision_cannot_silently_change_content(original, changed):
    if changed != original:
        assert store.decide(baseline(original), original, note(changed)) == 'revision-conflict'


def test_later_unrelated_revision_cannot_ack_an_earlier_request(tmp_path):
    (tmp_path / 'plan.md').write_text('draft')
    prepared = store.sync(tmp_path, 'plan.md', {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    before = (tmp_path / '.ntalab-sync.json').read_bytes()
    with pytest.raises(store.StoreError):
        store.ack(tmp_path, 'plan.md', prepared['token'], note('another change', 2))
    assert (tmp_path / '.ntalab-sync.json').read_bytes() == before


def test_lock_and_corrupt_checkpoint_are_preserved_for_recovery(tmp_path):
    lock = tmp_path / '.ntalab-sync.lock'
    lock.write_text('another-owner')
    with pytest.raises(store.StoreError):
        store.sync(tmp_path, 'plan.md', note('x'), 'team', 'ntalab/ws/api/features/demo')
    assert lock.read_text() == 'another-owner'
    lock.unlink()
    checkpoint = tmp_path / '.ntalab-sync.json'
    checkpoint.write_text('{broken')
    with pytest.raises(json.JSONDecodeError):
        store.sync(tmp_path, 'plan.md', note('x'), 'team', 'ntalab/ws/api/features/demo')
    assert checkpoint.read_text() == '{broken'
    assert not lock.exists()


def test_pending_request_survives_a_new_cli_process(tmp_path):
    (tmp_path / 'plan.md').write_text('draft')
    first = store.sync(tmp_path, 'plan.md', {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    result = subprocess.run([sys.executable, str(SCRIPT), 'sync', '--root', str(tmp_path),
                             '--file', 'plan.md', '--space', 'team', '--prefix',
                             'ntalab/ws/api/features/demo', '--remote', '-'],
                            input=json.dumps({'status': 'missing'}), capture_output=True, text=True)
    assert result.returncode == 3, result.stderr
    assert json.loads(result.stdout) == {'action': 'pending', 'token': first['token']}


@given(st.lists(st.tuples(st.sampled_from(['local', 'remote', 'sync', 'offline']),
                          st.text(alphabet='abc đ\n', max_size=12)), min_size=1, max_size=40))
@settings(deadline=None)
def test_generated_edit_and_sync_sequences_preserve_unpublished_work(operations):
    # Protocol model supplies CAS responses; no Orrery network is mocked or claimed.
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        file = root / 'plan.md'
        current = note('initial')
        store.sync(root, 'plan.md', current, 'team', 'ntalab/ws/api/features/demo')
        for action, content in operations:
            if action == 'local':
                file.write_text(content, encoding='utf-8')
            elif action == 'remote':
                current = note(content, current['revision_no'] + 1)
            else:
                before = file.read_text(encoding='utf-8')
                snapshot = {'status': 'offline'} if action == 'offline' else current
                result = store.sync(root, 'plan.md', snapshot, 'team', 'ntalab/ws/api/features/demo')
                if result['action'] == 'push':
                    args = result['request']['args']
                    assert args['base_revision'] == current['revision_no']
                    current = note(args['content'], current['revision_no'] + 1)
                    file.write_text(before + '\nedit-in-flight', encoding='utf-8')
                    store.ack(root, 'plan.md', result['token'], current)
                    assert file.read_text(encoding='utf-8') == before + '\nedit-in-flight'
                elif result['action'] != 'pull':
                    assert file.read_text(encoding='utf-8') == before


@given(TEXT, TEXT)
@settings(deadline=None)
def test_reviewed_rebase_preserves_local_draft_and_next_write_is_cas(local, remote):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        store.sync(root, 'plan.md', note('original'), 'team', 'ntalab/ws/api/features/demo')
        (root / 'plan.md').write_bytes(local.encode('utf-8'))
        latest = note(remote, 2)
        result = store.rebase(root, 'plan.md', latest)
        assert (root / 'plan.md').read_bytes().decode('utf-8') == local
        assert result['next_action'] == ('noop' if local == remote else 'push')
        prepared = store.sync(root, 'plan.md', latest, 'team', 'ntalab/ws/api/features/demo')
        if local != remote:
            assert prepared['action'] == 'push'
            assert prepared['request']['args']['base_revision'] == 2
        else:
            assert prepared['action'] == 'noop'


def test_rebase_cannot_bypass_pending_or_drop_decision_history(tmp_path):
    (tmp_path / 'plan.md').write_text('draft')
    store.sync(tmp_path, 'plan.md', {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    with pytest.raises(store.StoreError):
        store.rebase(tmp_path, 'plan.md', note('remote'))
    old = note('D-001: old')
    old['name'] = 'decisions.md'
    store.sync(tmp_path, 'decisions.md', old, 'team', 'ntalab/ws/api/features/demo')
    latest = {**old, 'revision_no': 2, 'content': 'D-001: old\nD-002: remote'}
    (tmp_path / 'decisions.md').write_text('D-001: old\nD-002: local')
    with pytest.raises(store.StoreError):
        store.rebase(tmp_path, 'decisions.md', latest)
    (tmp_path / 'decisions.md').write_text(latest['content'] + '\nD-003: local, supersedes D-002')
    assert store.rebase(tmp_path, 'decisions.md', latest)['next_action'] == 'push'


def test_first_contact_conflict_can_be_resolved_without_fabricating_a_checkpoint(tmp_path):
    (tmp_path / 'plan.md').write_text('reviewed merged local')
    latest = note('existing remote')
    assert store.sync(tmp_path, 'plan.md', latest, 'team', 'ntalab/ws/api/features/demo')['action'] == 'conflict'
    assert store.rebase(tmp_path, 'plan.md', latest)['next_action'] == 'push'
    assert store.sync(tmp_path, 'plan.md', latest, 'team', 'ntalab/ws/api/features/demo')['request']['args']['base_revision'] == 1


@given(st.sampled_from([None, [], True, {'version': True, 'files': {}},
                       {'version': 1, 'files': {'plan.md': []}},
                       {'version': 1, 'files': {'plan.md': {'base': {}}}},
                       {'version': 1, 'files': {'plan.md': {'pending': {'token': 'x'}}}}]))
def test_malformed_checkpoint_schema_is_rejected_without_modification(state):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        path = root / '.ntalab-sync.json'
        encoded = json.dumps(state).encode('utf-8')
        path.write_bytes(encoded)
        with pytest.raises(store.StoreError):
            store.sync(root, 'plan.md', note('remote'), 'team', 'ntalab/ws/api/features/demo')
        assert path.read_bytes() == encoded
        assert not (root / 'plan.md').exists()


@given(st.sampled_from(['api', 'web', 'worker']), TEXT)
@settings(deadline=None)
def test_coordinator_and_repo_documents_keep_independent_bindings(repo, content):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        shared_prefix = 'ntalab/ws/_workspace/features/demo'
        repo_prefix = f'ntalab/ws/{repo}/features/demo'
        flow_note = {**note('shared flow'), 'id': 'flow-id', 'path': shared_prefix, 'name': 'flow.md'}
        plan_note = {**note(content), 'id': 'plan-id', 'path': repo_prefix}
        assert store.sync(root, 'flow.md', flow_note, 'team', shared_prefix)['action'] == 'pull'
        assert store.sync(root, 'plan.md', plan_note, 'team', repo_prefix)['action'] == 'pull'
        (root / 'flow.md').write_text('changed flow', encoding='utf-8')
        (root / 'plan.md').write_bytes((content + '\nchanged plan').encode('utf-8'))
        flow_request = store.sync(root, 'flow.md', flow_note, 'team', shared_prefix)
        plan_request = store.sync(root, 'plan.md', plan_note, 'team', repo_prefix)
        store.ack(root, 'plan.md', plan_request['token'], {**plan_note, 'content': content + '\nchanged plan', 'revision_no': 2})
        store.cancel(root, 'flow.md', flow_request['token'])
        state = json.loads((root / '.ntalab-sync.json').read_text())
        assert state['files']['plan.md']['base']['revision'] == 2
        assert state['files']['flow.md']['base']['revision'] == 1
        assert state['files']['flow.md']['target']['prefix'] == shared_prefix
        with pytest.raises(store.StoreError):
            store.sync(root, 'plan.md', plan_note, 'team', shared_prefix)
        latest_flow = {**flow_note, 'revision_no': 2, 'content': 'remote changed flow'}
        store.rebase(root, 'flow.md', latest_flow)
        assert store.sync(root, 'flow.md', latest_flow, 'team', shared_prefix)['request']['args']['note_id'] == 'flow-id'


@pytest.mark.parametrize('pending', [False, True])
def test_legacy_binding_migrates_without_losing_baseline_or_pending(tmp_path, pending):
    destination = {'space': 'team', 'prefix': 'ntalab/ws/api/features/demo'}
    record = {'base': baseline('original')}
    if pending:
        record['pending'] = {'token': 'legacy-token', 'action': 'push', 'local': 'changed',
                             'note_id': 'note-1', 'revision': 1}
    path = tmp_path / '.ntalab-sync.json'
    original = {'version': 1, 'target': destination, 'files': {'plan.md': record}}
    path.write_text(json.dumps(original), encoding='utf-8')
    (tmp_path / 'plan.md').write_text('changed' if pending else 'original', encoding='utf-8')
    if not pending:
        assert store.sync(tmp_path, 'plan.md', note('original'), **destination)['action'] == 'noop'
    # A second document can bind to the coordinator without rebinding the legacy plan.
    flow_note = {**note('flow'), 'id': 'flow-id', 'name': 'flow.md', 'path': 'ntalab/ws/_workspace/features/demo'}
    store.sync(tmp_path, 'flow.md', flow_note, 'team', flow_note['path'])
    state = json.loads(path.read_text())
    assert state['version'] == 2 and 'target' not in state
    assert state['files']['plan.md']['target'] == destination
    if pending:
        assert state['files']['plan.md']['pending'] == record['pending']
        store.ack(tmp_path, 'plan.md', 'legacy-token', note('changed', 2))
        state = json.loads(path.read_text())
    assert state['files']['plan.md']['base'] == (store.checkpoint('changed', note('changed', 2)) if pending else record['base'])


@pytest.mark.parametrize('suffix', ['demo', 'with space', 'glob[ab]*?!#'])
def test_git_excludes_only_private_sync_artifacts_and_preserves_plan(tmp_path, suffix):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    root = tmp_path / 'plans' / suffix
    root.mkdir(parents=True)
    (root / 'plan.md').write_text('draft', encoding='utf-8')
    store.sync(root, 'plan.md', {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    checkpoint = root / '.ntalab-sync.json'
    assert subprocess.run(['git', 'check-ignore', '-q', str(checkpoint)], cwd=tmp_path).returncode == 0
    assert subprocess.run(['git', 'check-ignore', '-q', str(root / '.ntalab-sync.lock')], cwd=tmp_path).returncode == 0
    nested = root / 'issues'
    nested.mkdir()
    (nested / '.ntalab-tmp-fixture').write_text('private temporary content')
    staged = subprocess.check_output(['git', 'add', '--dry-run', '.'], cwd=tmp_path, text=True)
    assert '.ntalab-' not in staged and 'plan.md' in staged
    assert not (tmp_path / '.gitignore').exists()
    exclude = tmp_path / '.git/info/exclude'
    before = exclude.read_bytes()
    store.sync(root, 'plan.md', {'status': 'offline'}, 'team', 'ntalab/ws/api/features/demo')
    assert exclude.read_bytes() == before


@pytest.mark.parametrize('artifact', ['.ntalab-sync.json', '.ntalab-sync.lock'])
def test_git_tracked_private_artifacts_block_sync_without_changing_index(tmp_path, artifact):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    root = tmp_path / 'plans/demo'
    root.mkdir(parents=True)
    file = root / artifact
    file.write_text('PRIVATE CONTENT', encoding='utf-8')
    subprocess.run(['git', 'add', str(file)], cwd=tmp_path, check=True)
    index = subprocess.check_output(['git', 'ls-files', '--stage'], cwd=tmp_path)
    with pytest.raises(store.StoreError, match='tracked'):
        store.sync(root, 'plan.md', note('remote'), 'team', 'ntalab/ws/api/features/demo')
    assert file.read_text() == 'PRIVATE CONTENT'
    assert subprocess.check_output(['git', 'ls-files', '--stage'], cwd=tmp_path) == index
    assert not (root / 'plan.md').exists()


def test_git_exclusion_respects_linked_worktrees_and_keeps_tracked_plans(tmp_path):
    repo = tmp_path / 'main'
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    root = repo / 'plans/demo'
    root.mkdir(parents=True)
    (root / 'plan.md').write_text('tracked plan', encoding='utf-8')
    subprocess.run(['git', 'add', '.'], cwd=repo, check=True)
    subprocess.run(['git', '-c', 'user.name=Storage Test', '-c', 'user.email=test@example.invalid',
                    '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'test fixture'], cwd=repo, check=True)
    worktree = tmp_path / 'linked'
    subprocess.run(['git', 'worktree', 'add', '-qb', 'fixture', str(worktree)], cwd=repo, check=True)
    local = worktree / 'plans/demo'
    exclude_path = Path(subprocess.check_output(
        ['git', 'rev-parse', '--path-format=absolute', '--git-path', 'info/exclude'], cwd=worktree, text=True).strip())
    exclude_path.write_text('# existing rule without final newline', encoding='utf-8')
    tracked_before = subprocess.check_output(['git', 'ls-files', '--stage'], cwd=worktree)
    store.sync(local, 'plan.md', {'status': 'missing'}, 'team', 'ntalab/ws/api/features/demo')
    assert subprocess.run(['git', 'check-ignore', '-q', 'plans/demo/.ntalab-sync.json'], cwd=worktree).returncode == 0
    assert subprocess.check_output(['git', 'ls-files', '--stage'], cwd=worktree) == tracked_before
    assert exclude_path.read_text().startswith('# existing rule without final newline\n')
    assert '.ntalab-' not in subprocess.check_output(['git', 'add', '--dry-run', '.'], cwd=worktree, text=True)


def test_git_unignore_rule_blocks_private_writes(tmp_path):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    (tmp_path / '.gitignore').write_text('!.ntalab-sync.json\n', encoding='utf-8')
    with pytest.raises(store.StoreError, match='override'):
        store.sync(tmp_path, 'plan.md', note('remote'), 'team', 'ntalab/ws/api/features/demo')
    assert not (tmp_path / '.ntalab-sync.json').exists()
    assert not (tmp_path / '.ntalab-sync.lock').exists()
    assert not (tmp_path / 'plan.md').exists()


@pytest.mark.parametrize('artifact', ['.ntalab-sync.json', '.ntalab-sync.lock'])
@pytest.mark.parametrize('alias_kind', ['filename', 'directory', 'both'])
@pytest.mark.parametrize('ignore_case', ['true', 'false'])
def test_git_tracked_case_alias_blocks_sync_before_any_private_write(tmp_path, artifact, alias_kind, ignore_case):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    subprocess.run(['git', 'config', 'core.ignorecase', ignore_case], cwd=tmp_path, check=True)
    root = tmp_path / 'Plans/Demo'
    root.mkdir(parents=True)
    if not (tmp_path / 'plans/demo').exists():
        pytest.skip('Requires a case-insensitive filesystem')
    indexed_file = root / (artifact.upper() if alias_kind in ('filename', 'both') else artifact)
    original = json.dumps({'version': 1, 'files': {}}) if artifact.endswith('.json') else 'lock owner'
    indexed_file.write_text(original, encoding='utf-8')
    subprocess.run(['git', 'add', str(indexed_file)], cwd=tmp_path, check=True)
    requested_root = tmp_path / 'plans/demo' if alias_kind in ('directory', 'both') else root
    index_before = subprocess.check_output(['git', 'ls-files', '--stage'], cwd=tmp_path)
    exclude = tmp_path / '.git/info/exclude'
    exclude_before = exclude.read_bytes()
    with pytest.raises(store.StoreError, match='tracked'):
        store.sync(requested_root, 'plan.md', note('PRIVATE BASELINE MUST NOT BE WRITTEN'),
                   'team', 'ntalab/ws/api/features/demo')
    assert indexed_file.read_text() == original
    assert subprocess.check_output(['git', 'ls-files', '--stage'], cwd=tmp_path) == index_before
    assert exclude.read_bytes() == exclude_before
    assert not (root / 'plan.md').exists()
    if artifact.endswith('.json'):
        assert not (root / '.ntalab-sync.lock').exists()


def test_git_tracked_hardlink_case_alias_is_detected_by_file_identity(tmp_path):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    root = tmp_path / 'plans/demo'
    root.mkdir(parents=True)
    upper = root / '.NTALAB-SYNC.JSON'
    upper.write_text(json.dumps({'version': 1, 'files': {}}), encoding='utf-8')
    lower = root / '.ntalab-sync.json'
    if not lower.exists():
        lower.hardlink_to(upper)
    subprocess.run(['git', 'add', str(upper)], cwd=tmp_path, check=True)
    before = upper.read_bytes()
    with pytest.raises(store.StoreError, match='tracked'):
        store.sync(root, 'plan.md', note('PRIVATE BASELINE'), 'team', 'ntalab/ws/api/features/demo')
    assert upper.read_bytes() == before and lower.read_bytes() == before
    assert not (root / 'plan.md').exists()


def test_git_missing_tracked_case_variant_blocks_sync_without_recreating_it(tmp_path):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    upper = tmp_path / '.NTALAB-SYNC.JSON'
    upper.write_text(json.dumps({'version': 1, 'files': {}}), encoding='utf-8')
    subprocess.run(['git', 'add', str(upper)], cwd=tmp_path, check=True)
    upper.unlink()
    before = subprocess.check_output(['git', 'ls-files', '--stage'], cwd=tmp_path)
    with pytest.raises(store.StoreError, match='tracked'):
        store.sync(tmp_path, 'plan.md', note('PRIVATE BASELINE'), 'team', 'ntalab/ws/api/features/demo')
    assert not (tmp_path / '.ntalab-sync.json').exists()
    assert not (tmp_path / '.ntalab-sync.lock').exists()
    assert not (tmp_path / 'plan.md').exists()
    assert subprocess.check_output(['git', 'ls-files', '--stage'], cwd=tmp_path) == before


def test_distinct_case_sensitive_file_is_not_treated_as_the_checkpoint(tmp_path):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    upper = tmp_path / '.NTALAB-SYNC.JSON'
    upper.write_text('unrelated tracked file', encoding='utf-8')
    lower = tmp_path / '.ntalab-sync.json'
    if lower.exists():
        pytest.skip('Requires a case-sensitive filesystem with two distinct files')
    lower.write_text(json.dumps({'version': 1, 'files': {}}), encoding='utf-8')
    subprocess.run(['git', 'add', str(upper)], cwd=tmp_path, check=True)
    before = upper.read_bytes()
    assert store.sync(tmp_path, 'plan.md', note('draft'), 'team', 'ntalab/ws/api/features/demo')['action'] == 'pull'
    assert upper.read_bytes() == before


@pytest.mark.parametrize('alias_kind', ['filename', 'directory', 'both'])
def test_git_excludes_untracked_case_alias_even_when_offline(tmp_path, alias_kind):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    subprocess.run(['git', 'config', 'core.ignorecase', 'false'], cwd=tmp_path, check=True)
    root = tmp_path / 'Plans/Demo'
    root.mkdir(parents=True)
    if not (tmp_path / 'plans/demo').exists():
        pytest.skip('Requires a case-insensitive filesystem')
    checkpoint = root / ('.NTALAB-SYNC.JSON' if alias_kind in ('filename', 'both') else '.ntalab-sync.json')
    checkpoint.write_text(json.dumps({'version': 1, 'files': {}}), encoding='utf-8')
    original = checkpoint.read_bytes()
    requested = tmp_path / 'plans/demo' if alias_kind in ('directory', 'both') else root
    # An existing installation may already have lowercase-only excludes from dev.2.
    exclude = tmp_path / '.git/info/exclude'
    prefix = requested.relative_to(tmp_path).as_posix()
    old_rules = '\n'.join('/' + prefix + '/' + name for name in (
        '.ntalab-sync.json', '.ntalab-sync.lock', '**/.ntalab-tmp-*')) + '\n'
    exclude.write_text(old_rules, encoding='utf-8')
    (root / 'spec.md').write_text('public spec', encoding='utf-8')
    assert store.sync(requested, 'plan.md', {'status': 'offline'}, 'team', 'ntalab/ws/api/features/demo')['action'] == 'offline'
    assert checkpoint.read_bytes() == original
    staged = subprocess.check_output(['git', 'add', '--dry-run', '.'], cwd=tmp_path, text=True)
    assert '.ntalab-' not in staged.lower() and 'spec.md' in staged
    assert exclude.read_text().startswith(old_rules)
