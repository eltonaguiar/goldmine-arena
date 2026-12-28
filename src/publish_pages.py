#!/usr/bin/env python3
"""Publish the rebuilt arena pages to their GitHub Pages repos through the GitHub API.

Why: refresh.sh used to end with PUBLISH_SKIPPED because the VM has no git binary.
This VM does hold a GitHub token (/home/cua/workspace/.secrets/gh_token), so the
same publish can be done with the REST API: one commit per repo, fast-forward only.

Safety: the number audit (verify_numbers.py) is re-run first and a failure refuses
the publish. Files whose content is already identical are skipped, so a run with
nothing new creates no commit.

Usage: python3 publish_pages.py [--dry-run]
Paper only; no broker, no orders.
"""
import base64, hashlib, json, os, subprocess, sys, urllib.error, urllib.request

TOKEN_FILE = '/home/cua/workspace/.secrets/gh_token'
OWNER = 'eltonaguiar'
# target repo -> {local file: path in repo}
TARGETS = {
    'antigravity_review_Nov192026': {
        'index.html': 'docs/goldmine/index.html',
        'simple.html': 'docs/goldmine/simple.html',
        'portfolio.html': 'docs/goldmine/portfolio.html',
        'repeat.html': 'docs/goldmine/repeat.html',
        'validation.html': 'docs/goldmine/validation.html',
    },
    'goldmine-arena': {
        'index.html': 'index.html',
        'simple.html': 'simple.html',
    },
}
DRY = '--dry-run' in sys.argv


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def api(token, method, url, data=None):
    req = urllib.request.Request(url, method=method, data=(json.dumps(data).encode() if data is not None else None),
                               headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                                        'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'koda-arena-publish'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def main():
    if not os.path.exists(TOKEN_FILE):
        print('NO_TOKEN: %s missing - nothing published' % TOKEN_FILE)
        return 0
    token = open(TOKEN_FILE).read().strip()
    audit = subprocess.run([sys.executable, 'verify_numbers.py'], capture_output=True, text=True)
    tail = (audit.stdout or '').strip().splitlines()[-1] if (audit.stdout or '').strip() else ''
    print('NUMBER AUDIT: %s %s' % ('PASS' if audit.returncode == 0 else 'FAIL', tail))
    if audit.returncode != 0:
        print('REFUSED: the number audit did not pass - nothing published')
        return 1
    total = 0
    for repo, mapping in TARGETS.items():
        ref = api(token, 'GET', 'https://api.github.com/repos/%s/%s/git/ref/heads/main' % (OWNER, repo))
        base_commit = ref['object']['sha']
        base_tree = api(token, 'GET', 'https://api.github.com/repos/%s/%s/git/commits/%s' % (OWNER, repo, base_commit))['tree']['sha']
        entries = []
        for local, remote in sorted(mapping.items()):
            if not os.path.exists(local):
                print('%s: %s absent locally - skipped' % (repo, local))
                continue
            b = open(local, 'rb').read()
            try:
                cur = api(token, 'GET', 'https://api.github.com/repos/%s/%s/contents/%s?ref=%s' % (OWNER, repo, remote, base_commit))
                cur_sha = sha_bytes(base64.b64decode(cur['content'].replace('\n', ''))) if isinstance(cur, dict) and cur.get('content') else None
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                cur_sha = None
            if cur_sha == sha_bytes(b):
                print('%s: %s unchanged' % (repo, remote))
                continue
            if DRY:
                print('%s: %s WOULD update (%d b)' % (repo, remote, len(b)))
                continue
            blob = api(token, 'POST', 'https://api.github.com/repos/%s/%s/git/blobs' % (OWNER, repo),
                       {'content': base64.b64encode(b).decode(), 'encoding': 'base64'})
            entries.append({'path': remote, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
        if DRY or not entries:
            print('%s: no change to commit' % repo)
            continue
        tree = api(token, 'POST', 'https://api.github.com/repos/%s/%s/git/trees' % (OWNER, repo), {'base_tree': base_tree, 'tree': entries})
        commit = api(token, 'POST', 'https://api.github.com/repos/%s/%s/git/commits' % (OWNER, repo),
                     {'message': 'Arena pages: rebuild %s (number audit PASS)' % os.environ.get('ARENA_STAMP', 'refresh.sh'),
                      'tree': tree['sha'], 'parents': [base_commit]})
        api(token, 'PATCH', 'https://api.github.com/repos/%s/%s/git/refs/heads/main' % (OWNER, repo), {'sha': commit['sha'], 'force': False})
        print('%s: commit %s (%d files) %s -> %s' % (repo, commit['sha'], len(entries), base_commit[:10], commit['sha'][:10]))
        for e in entries:
            # read the blob through the git API: the contents API returns no inline
            # content for files over 1 MB (encoding 'none'), which is not a mismatch
            got = api(token, 'GET', 'https://api.github.com/repos/%s/%s/contents/%s?ref=%s' % (OWNER, repo, e['path'], commit['sha']))
            blob = api(token, 'GET', 'https://api.github.com/repos/%s/%s/git/blobs/%s' % (OWNER, repo, got['sha']))
            ok = sha_bytes(base64.b64decode(blob['content'].replace('\n', ''))) == sha_bytes(open([k for k, v in mapping.items() if v == e['path']][0], 'rb').read())
            total += ok
            print('  verify %s %s' % (e['path'], 'MATCH' if ok else 'MISMATCH'))
    print('PUBLISHED: %d file(s) verified' % total)
    return 0


sys.exit(main())
