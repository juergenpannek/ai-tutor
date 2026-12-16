#!/usr/bin/env python3
"""Publish a release baseline of this repository to the GitHub mirror.

GitLab is the main repository. A release is an annotated tag release-<YYYY-MM-DD> on
main there. This script makes one commit on the main branch of the GitHub mirror with
exactly the files of that tag; its only parent is the previous baseline on GitHub, so the
commits between two releases are never transferred. The same tag is set on GitHub.

    python3 publish_github.py release-2026-12-09 [--dry-run]

Settings come from the environment or from .env (gitignored, template .env.example):
AI_TUTOR_GITHUB_REPO (owner/name), AI_TUTOR_GITHUB_TOKEN_FILE (file with a token that may
write the repository's contents) and optionally AI_TUTOR_GITHUB_EMAIL (author address,
default: <owner>@users.noreply.github.com). The token is passed only in the command and
never stored. Python standard library and git only.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAG_RE = re.compile(r'release-\d{4}-\d{2}-\d{2}')
BRANCH = 'main'


def local_setting(name):
    """A local setting from the environment or from .env in the repository (gitignored)."""
    if os.environ.get(name):
        return os.path.expanduser(os.path.expandvars(os.environ[name]))
    env = HERE / '.env'
    for line in env.read_text(encoding='utf-8').splitlines() if env.is_file() else []:
        key, sep, value = line.strip().partition('=')
        if sep and key == name and value.strip().strip('"\''):
            return os.path.expanduser(os.path.expandvars(value.strip().strip('"\'')))
    return None


def git(*args, cwd=HERE, env=None, secret=None, check=True, stdin=None):
    """Run git; the secret (the token) never appears in what is printed."""
    result = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, input=stdin,
                            env={**os.environ, **(env or {})})
    if check and result.returncode:
        message = (result.stderr or result.stdout).strip()
        if secret:
            message = message.replace(secret, '***')
        sys.exit(f'git {args[0]} failed: {message}')
    return result.stdout.strip() if check else result


def release_tag(name, cwd=HERE):
    """Commit, tree and tagger date of an annotated release tag that is part of origin/main."""
    if not TAG_RE.fullmatch(name):
        sys.exit(f'{name}: a release tag is named release-<YYYY-MM-DD>')
    if git('cat-file', '-t', name, cwd=cwd, check=False).stdout.strip() != 'tag':
        sys.exit(f'{name}: no annotated tag of this name (create it on main: git tag -a {name} -m "...")')
    commit = git('rev-parse', f'{name}^{{commit}}', cwd=cwd)
    upstream = f'refs/remotes/origin/{BRANCH}'
    if git('rev-parse', '--verify', '-q', upstream, cwd=cwd, check=False).returncode:
        sys.exit(f'{name}: origin/{BRANCH} is unknown here; fetch {BRANCH} from GitLab first (git fetch origin)')
    if git('merge-base', '--is-ancestor', commit, upstream, cwd=cwd, check=False).returncode:
        sys.exit(f'{name}: the tagged commit is not on origin/{BRANCH}; merge and push it to GitLab first')
    date = git('for-each-ref', '--format=%(taggerdate:iso-strict)', f'refs/tags/{name}', cwd=cwd)
    return {'name': name, 'commit': commit, 'tree': git('rev-parse', f'{name}^{{tree}}', cwd=cwd), 'date': date}


def identity(author_name, author_email, date):
    return {'GIT_AUTHOR_NAME': author_name, 'GIT_AUTHOR_EMAIL': author_email, 'GIT_AUTHOR_DATE': date,
            'GIT_COMMITTER_NAME': author_name, 'GIT_COMMITTER_EMAIL': author_email, 'GIT_COMMITTER_DATE': date}


def baseline_commit(release, parent, author_name, author_email, cwd=HERE):
    """A commit with the files of the release whose only parent is the previous baseline (or none)."""
    message = (f'Baseline {release["name"]}\n\n'
               f'Files of the tag {release["name"]} of the main repository (commit {release["commit"]}).\n'
               f'The commits between two baselines are kept only there.\n')
    args = ['commit-tree', release['tree']] + (['-p', parent] if parent else [])
    return git(*args, cwd=cwd, stdin=message, env=identity(author_name, author_email, release['date']))


def baseline_tag(release, commit, author_name, author_email, cwd=HERE):
    """An annotated tag object of the release's name that points at the baseline commit."""
    stamp = git('show', '-s', '--format=%at %ai', commit, cwd=cwd).split()
    zone = stamp[-1]
    text = (f'object {commit}\ntype commit\ntag {release["name"]}\n'
            f'tagger {author_name} <{author_email}> {stamp[0]} {zone}\n\n'
            f'Baseline {release["name"]} (main repository commit {release["commit"]})\n')
    return git('mktag', cwd=cwd, stdin=text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('tag', help='release tag, release-<YYYY-MM-DD>')
    parser.add_argument('--dry-run', action='store_true', help='build the baseline commit, but push nothing')
    args = parser.parse_args()

    repo = local_setting('AI_TUTOR_GITHUB_REPO')
    token_file = local_setting('AI_TUTOR_GITHUB_TOKEN_FILE')
    if not repo or not re.fullmatch(r'[\w.-]+/[\w.-]+', repo):
        sys.exit('set AI_TUTOR_GITHUB_REPO=<owner>/<name> in .env (see .env.example)')
    if not token_file or not Path(token_file).is_file():
        sys.exit('set AI_TUTOR_GITHUB_TOKEN_FILE in .env to the file with your GitHub token (see .env.example)')
    token = Path(token_file).read_text(encoding='utf-8').strip()
    owner = repo.split('/')[0]
    email = local_setting('AI_TUTOR_GITHUB_EMAIL') or f'{owner}@users.noreply.github.com'
    name = git('config', 'user.name', check=False).stdout.strip() or owner
    url = f'https://x-access-token:{token}@github.com/{repo}.git'
    publish(args.tag, url, name, email, args.dry_run, secret=token)
    if not args.dry_run:
        print(f'see https://github.com/{repo} (branch {BRANCH}, tag {args.tag})')


def publish(tag_name, url, name, email, dry_run=False, secret=None, cwd=HERE):
    """Publish the release tag tag_name to the repository at url (GitHub, or a local path in tests)."""
    release = release_tag(tag_name, cwd)
    remote = git('ls-remote', url, f'refs/heads/{BRANCH}', f'refs/tags/{release["name"]}', secret=secret, cwd=cwd)
    refs = dict(reversed(line.split('\t')) for line in remote.splitlines())
    if f'refs/tags/{release["name"]}' in refs:
        sys.exit(f'{release["name"]} is already on GitHub; a baseline is never moved')
    parent = refs.get(f'refs/heads/{BRANCH}')
    if parent:
        git('fetch', '-q', '--no-tags', url, f'+refs/heads/{BRANCH}:refs/remotes/github/{BRANCH}',
            secret=secret, cwd=cwd)
        if git('rev-parse', f'{parent}^{{tree}}', cwd=cwd) == release['tree']:
            sys.exit(f'GitHub already has exactly the files of {release["name"]}; nothing to publish')

    commit = baseline_commit(release, parent, name, email, cwd)
    tag = baseline_tag(release, commit, name, email, cwd)
    print(f'{release["name"]}: GitLab commit {release["commit"][:10]} -> baseline commit {commit[:10]} '
          f'({"after " + parent[:10] if parent else "first baseline"}), author {name} <{email}>')
    if dry_run:
        print('dry run: nothing pushed')
        return None
    git('push', '-q', url, f'{commit}:refs/heads/{BRANCH}', f'{tag}:refs/tags/{release["name"]}',
        secret=secret, cwd=cwd)
    print(f'pushed {release["name"]}')
    return commit


if __name__ == '__main__':
    main()
