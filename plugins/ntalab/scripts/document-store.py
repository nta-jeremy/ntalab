#!/usr/bin/env python3
"""Local Markdown checkpoints and revision-bound Orrery MCP requests; no network."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import uuid


class StoreError(ValueError):
    pass


def decode_json(data):
    return json.loads(data.decode('utf-8-sig'))


def workspace_key(root):
    return 'ws-' + hashlib.sha256(str(Path(root).resolve()).encode('utf-8')).hexdigest()


def relative_path(value):
    path = PurePosixPath(value)
    if (not value or path.is_absolute() or str(path) != value or '\\' in value
            or ':' in value or any(ord(c) < 32 for c in value)
            or any(part.startswith('.') for part in path.parts) or path.suffix != '.md'):
        raise StoreError('Expected a relative Markdown path without hidden segments or traversal')
    return path


def target(prefix, relative):
    path = relative_path(prefix + '/' + relative)
    return str(path.parent), path.name


def feature_path(prefix, relative):
    parts = relative_path(relative).parts
    location = PurePosixPath(prefix).parts
    if (len(location) != 5 or location[0] != 'ntalab' or location[3] != 'features'
            or not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', location[1])
            or parts[0] in ('context', 'adr')
            or parts[-1] in ('rules.md', 'GLOSSARY.md', 'GLOSSARY-MAP.md')):
        raise StoreError('Sync handles feature documents only; shared rules/glossary/ADR require their review policy')
    return target(prefix, relative)


def checked_note(remote):
    if (not isinstance(remote, dict) or not isinstance(remote.get('content'), str)
            or not isinstance(remote.get('id'), str) or not remote['id']
            or type(remote.get('revision_no')) is not int or remote['revision_no'] < 1):
        raise StoreError('Expected a complete successful note response with content, id and revision_no')
    return remote


def decide(base, local, remote):
    """Classify without changing either side; absence and transport failure are distinct."""
    if not isinstance(remote, dict):
        raise StoreError('Expected a JSON note object or explicit missing/offline status')
    if remote.get('status') == 'offline':
        return 'offline'
    if remote.get('status') == 'missing':
        if base:
            return 'remote-missing'
        return 'create' if local is not None else 'noop'
    checked_note(remote)
    if base:
        if remote['id'] != base['note_id']:
            return 'identity-conflict'
        if remote['revision_no'] < base['revision']:
            return 'stale'
        if remote['revision_no'] == base['revision'] and remote['content'] != base['remote']:
            return 'revision-conflict'
    if local is None:
        return 'local-missing' if base else 'pull'
    if not base:
        return 'adopt' if local == remote['content'] else 'conflict'
    local_changed = local != base['local']
    remote_changed = remote['content'] != base['remote']
    if not local_changed and not remote_changed:
        return 'noop' if remote['revision_no'] == base['revision'] else 'adopt'
    if local == remote['content']:
        return 'adopt'
    if local_changed and remote_changed:
        return 'conflict'
    return 'push' if local_changed else 'pull'


def local_path(root, relative):
    path = root
    for part in relative_path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise StoreError('Symlinked documents and directories are not supported')
    return path


def read_local(path):
    return path.read_bytes().decode('utf-8') if path.exists() else None


def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.ntalab-tmp-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def protect_git_state(root):
    """Exclude private artifacts locally without hiding or unstaging plan files."""
    workdir = root

    def git(*args):
        return subprocess.run(['git', '-C', str(workdir), *args],
                              capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C'})

    repo = git('rev-parse', '--show-toplevel')
    if repo.returncode:
        if 'not a git repository' in repo.stderr:
            return
        raise StoreError('Cannot inspect Git repository; private sync state was not written')
    workdir = Path(repo.stdout.rstrip('\n')).resolve()
    relative = root.resolve().relative_to(workdir).as_posix()
    prefix = '' if relative == '.' else relative + '/'
    names = [prefix + '.ntalab-sync.json', prefix + '.ntalab-sync.lock']
    tracked = git('ls-files', '--cached', '-z', '--', *(':(icase,literal)' + name for name in names))
    if tracked.returncode:
        raise StoreError('Cannot inspect Git index; private sync state was not written')
    for indexed in filter(None, tracked.stdout.split('\0')):
        for name in names:
            if indexed.casefold() != name.casefold():
                continue
            if indexed == name:
                raise StoreError('Private sync state is tracked by Git; review and untrack it explicitly before syncing')
            try:
                same_file = (workdir / indexed).samefile(workdir / name)
            except FileNotFoundError as error:
                raise StoreError('A case variant of private sync state is tracked but missing; resolve it before syncing') from error
            if same_file:
                raise StoreError('Private sync state is tracked by Git through a case alias; resolve it before syncing')
    if '\n' in prefix or '\r' in prefix:
        raise StoreError('Cannot safely exclude sync state under a path containing newlines')
    def ignore_literal(value):
        return ''.join('[' + char.lower() + char.upper() + ']' if char.isascii() and char.isalpha()
                       else '\\' + char if char in '\\*?[]#! ' else char for char in value)

    # Ignore filesystem case aliases even when Git's core.ignorecase is false.
    patterns = ['/' + ignore_literal(name) for name in names]
    patterns.append('/' + ignore_literal(prefix) + '**/' + ignore_literal('.ntalab-tmp-') + '*')
    probes = [*names, prefix + '.ntalab-tmp-probe', prefix + 'issues/.ntalab-tmp-probe']
    probes += [''.join(char.upper() if char.isascii() else char for char in name) for name in probes]
    ignored = [git('check-ignore', '-q', '--', name) for name in probes]
    if any(result.returncode not in (0, 1) for result in ignored):
        raise StoreError('Cannot verify private Git exclusions')
    if all(result.returncode == 0 for result in ignored):
        return
    location = git('rev-parse', '--path-format=absolute', '--git-path', 'info/exclude')
    if location.returncode:
        raise StoreError('Cannot locate worktree Git exclusions')
    exclude = Path(location.stdout.rstrip('\n'))
    exclude.parent.mkdir(parents=True, exist_ok=True)
    # One append preserves existing rules, including a final line without a newline.
    with exclude.open('ab') as output:
        output.write(('\n' + '\n'.join(patterns) + '\n').encode('utf-8'))
    if any(git('check-ignore', '-q', '--', name).returncode != 0 for name in probes):
        raise StoreError('Git rules override private exclusions; resolve them before syncing')


@contextmanager
def locked(root):
    root = Path(root).absolute()
    if root.is_symlink() or not root.is_dir():
        raise StoreError('Document root must be an existing non-symlink directory')
    protect_git_state(root)
    lock = root / '.ntalab-sync.lock'
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise StoreError('Sync lock exists; inspect its owner before recovery') from error
    try:
        with os.fdopen(fd, 'w') as output:
            output.write(str(os.getpid()))
        state_path = root / '.ntalab-sync.json'
        if state_path.is_symlink():
            raise StoreError('Symlinked checkpoint is not supported')
        state = decode_json(state_path.read_bytes()) if state_path.exists() else {
            'version': 2, 'files': {}}
        if (not isinstance(state, dict) or type(state.get('version')) is not int
                or state['version'] not in (1, 2) or not isinstance(state.get('files'), dict)):
            raise StoreError('Unsupported or invalid checkpoint; preserve it for recovery')
        if 'target' in state and (not isinstance(state['target'], dict)
                or not all(isinstance(state['target'].get(key), str) and state['target'][key]
                           for key in ('space', 'prefix'))):
            raise StoreError('Invalid checkpoint target; preserve it for recovery')
        for record in state['files'].values():
            if not isinstance(record, dict):
                raise StoreError('Invalid checkpoint record; preserve it for recovery')
            if state['version'] == 1 and 'target' in state:
                record['target'] = state['target'].copy()
            if (record and (not isinstance(record.get('target'), dict)
                    or not all(isinstance(record['target'].get(key), str) and record['target'][key]
                               for key in ('space', 'prefix')))):
                raise StoreError('Invalid document target; preserve it for recovery')
            if 'base' in record:
                base = record['base']
                if (not isinstance(base, dict)
                        or not all(isinstance(base.get(key), str) for key in ('note_id', 'local', 'remote'))
                        or not base['note_id'] or type(base.get('revision')) is not int or base['revision'] < 1):
                    raise StoreError('Invalid checkpoint baseline; preserve it for recovery')
            if 'pending' in record:
                pending = record['pending']
                if (not isinstance(pending, dict) or not isinstance(pending.get('token'), str)
                        or not pending['token'] or not isinstance(pending.get('local'), str)
                        or pending.get('action') not in ('create', 'push')
                        or type(pending.get('revision')) is not int or pending['revision'] < 0
                        or ('note_id' not in pending)
                        or (pending['note_id'] is not None and not isinstance(pending['note_id'], str))):
                    raise StoreError('Invalid checkpoint request; preserve it for recovery')
        state.pop('target', None)
        state['version'] = 2
        yield root, state_path, state
    finally:
        lock.unlink()


def save(path, state):
    atomic_write(path, (json.dumps(state, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def checkpoint(local, remote):
    return {'note_id': remote['id'], 'revision': remote['revision_no'],
            'local': local, 'remote': remote['content']}


def verify_target(remote, space, prefix, relative):
    checked_note(remote)
    folder, name = target(prefix, relative)
    if (remote.get('space'), remote.get('path'), remote.get('name')) != (space, folder, name):
        raise StoreError('Note response belongs to a different space, folder or name')


def sync(root, relative, remote, space, prefix):
    folder, name = feature_path(prefix, relative)
    if not isinstance(remote, dict):
        raise StoreError('Expected a JSON note object or explicit missing/offline status')
    if not space or space == '~':
        raise StoreError('Use the resolved Orrery space slug, not an alias')
    with locked(root) as (root, state_path, state):
        destination = {'space': space, 'prefix': prefix}
        record = state['files'].get(relative, {})
        if 'target' in record and record['target'] != destination:
            raise StoreError('Checkpoint target is already bound; migrate explicitly instead of rebinding')
        path = local_path(root, relative)
        local = read_local(path)
        if record.get('pending'):
            return {'action': 'pending', 'token': record['pending']['token']}
        base = record.get('base')
        if remote.get('status') not in ('missing', 'offline'):
            verify_target(remote, space, prefix, relative)
        action = decide(base, local, remote)
        if name == 'decisions.md' and base and (
                (local is not None and not local.startswith(base['local']))
                or ('content' in remote and not remote['content'].startswith(base['remote']))):
            action = 'append-conflict'
        if action not in ('create', 'push', 'pull', 'adopt'):
            if action == 'conflict' and 'target' not in record:
                state['files'][relative] = {**record, 'target': destination}
                save(state_path, state)
            return {'action': action}
        record['target'] = destination
        if action in ('pull', 'adopt'):
            if action == 'pull':
                # Cooperating writers hold this lock; editors must pause during a pull.
                if read_local(path) != local:
                    raise StoreError('Document changed during pull; retry after writers stop')
                atomic_write(path, remote['content'].encode('utf-8'))
                local = remote['content']
            state['files'][relative] = {'target': destination, 'base': checkpoint(local, remote)}
            save(state_path, state)
            return {'action': action, 'revision': remote['revision_no']}
        token = uuid.uuid4().hex
        pending = {'token': token, 'action': action, 'local': local,
                   'note_id': remote.get('id'), 'revision': remote.get('revision_no', 0)}
        state['files'][relative] = {**record, 'pending': pending}
        save(state_path, state)
        args = {'space': space, 'path': folder, 'name': name, 'content': local}
        if action == 'push':
            args = {'note_id': remote['id'], 'base_revision': remote['revision_no'], 'content': local}
        return {'action': action, 'token': token,
                'request': {'tool': 'note_create' if action == 'create' else 'note_update', 'args': args}}


def ack(root, relative, token, remote):
    with locked(root) as (root, state_path, state):
        relative_path(relative)
        record = state['files'].get(relative, {})
        pending = record.get('pending')
        if not pending or pending['token'] != token:
            raise StoreError('No matching pending request; checkpoint unchanged')
        verify_target(remote, record['target']['space'], record['target']['prefix'], relative)
        if pending['note_id'] is not None and remote['id'] != pending['note_id']:
            raise StoreError('Acknowledgement changed note identity')
        if remote['revision_no'] != pending['revision'] + 1:
            raise StoreError('Acknowledgement must be the immediate successor of the requested revision')
        state['files'][relative] = {'target': record['target'], 'base': checkpoint(pending['local'], remote)}
        save(state_path, state)
        # Never overwrite the file here: another editor may have changed it during MCP.
        return {'action': 'acknowledged', 'revision': remote['revision_no']}


def cancel(root, relative, token):
    with locked(root) as (root, state_path, state):
        relative_path(relative)
        record = state['files'].get(relative, {})
        if record.get('pending', {}).get('token') != token:
            raise StoreError('No matching pending request')
        del record['pending']
        save(state_path, state)
        return {'action': 'cancelled'}


def rebase(root, relative, remote):
    """Accept the reviewed remote as merge ancestor; leave the resolved local draft intact."""
    with locked(root) as (root, state_path, state):
        record = state['files'].get(relative, {})
        if 'target' not in record or record.get('pending'):
            raise StoreError('Resolve pending results and bind the target before rebasing')
        feature_path(record['target']['prefix'], relative)
        verify_target(remote, record['target']['space'], record['target']['prefix'], relative)
        base = record.get('base')
        if base and (remote['id'] != base['note_id'] or remote['revision_no'] < base['revision']
                     or (remote['revision_no'] == base['revision'] and remote['content'] != base['remote'])):
            raise StoreError('Rebase cannot replace note identity or accept a stale/inconsistent revision')
        local = read_local(local_path(root, relative))
        if local is None:
            raise StoreError('Rebase requires a reviewed local draft')
        if PurePosixPath(relative).name == 'decisions.md' and (
                not local.startswith(remote['content'])
                or (base and not remote['content'].startswith(base['remote']))):
            raise StoreError('Resolved decision log must preserve the complete remote history as a prefix')
        state['files'][relative] = {'target': record['target'], 'base': checkpoint(remote['content'], remote)}
        save(state_path, state)
        return {'action': 'rebased', 'revision': remote['revision_no'],
                'next_action': 'noop' if local == remote['content'] else 'push'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    identity = sub.add_parser('workspace-key')
    identity.add_argument('workspace_root')
    for command in ('sync', 'ack', 'cancel', 'rebase'):
        child = sub.add_parser(command)
        child.add_argument('--root', required=True)
        child.add_argument('--file', required=True)
        if command != 'cancel':
            child.add_argument('--remote', required=True, help='JSON note response or explicit status; - reads stdin')
        if command == 'sync':
            child.add_argument('--space', required=True)
            child.add_argument('--prefix', required=True)
        elif command in ('ack', 'cancel'):
            child.add_argument('--token', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'workspace-key':
            result = {'workspace_key': workspace_key(args.workspace_root)}
        else:
            remote = None
            if args.command != 'cancel':
                data = sys.stdin.buffer.read() if args.remote == '-' else Path(args.remote).read_bytes()
                remote = decode_json(data)
            if args.command == 'sync':
                result = sync(args.root, args.file, remote, args.space, args.prefix)
            elif args.command == 'ack':
                result = ack(args.root, args.file, args.token, remote)
            elif args.command == 'cancel':
                result = cancel(args.root, args.file, args.token)
            else:
                result = rebase(args.root, args.file, remote)
        print(json.dumps(result, ensure_ascii=False))
        return 3 if result.get('action') in (
            'conflict', 'append-conflict', 'identity-conflict', 'revision-conflict',
            'stale', 'remote-missing', 'local-missing', 'pending') else 0
    except (StoreError, OSError, UnicodeError, json.JSONDecodeError) as error:
        print(json.dumps({'error': str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
