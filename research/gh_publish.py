#!/usr/bin/env python3
"""Publish local files to a GitHub repo with the REST API (git is not installed on the VM).

Usage: gh_publish.py <owner/repo> <branch> <commit message> <local path> [<local path> ...]
Each local path is stored in the repo at its path relative to the goldmine root.
Prints the new commit sha, then reads every file back and compares bytes.
"""
import base64, json, os, sys, urllib.request

TOKEN = open('/home/cua/workspace/.secrets/gh_token').read().strip()
ROOT = '/home/cua/workspace/goldmine'
API = 'https://api.github.com'


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + TOKEN,
                                          'Accept': 'application/vnd.github+json',
                                          'User-Agent': 'goldmine-publisher'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    repo, branch, msg = sys.argv[1:4]
    files = sys.argv[4:]
    ref = call('GET', '/repos/%s/git/ref/heads/%s' % (repo, branch))
    parent = ref['object']['sha']
    head_tree = call('GET', '/repos/%s/git/trees/%s?recursive=0' % (repo, ref['object']['sha']))
    present = {e['path']: e['sha'] for e in head_tree.get('tree', []) if e['type'] == 'blob'}
    tree, changed = [], 0
    for f in files:
        rel = os.path.relpath(os.path.abspath(f), ROOT)
        data = open(f, 'rb').read()
        blob = call('POST', '/repos/%s/git/blobs' % repo,
                    {'content': base64.b64encode(data).decode(), 'encoding': 'base64'})
        tree.append({'path': rel, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
        same = present.get(rel) == blob['sha']
        changed += not same
        print('blob %s %s%s' % (blob['sha'][:10], rel, ' (unchanged)' if same else ''))
    if not changed:
        print('nothing changed: no commit made (would have been empty)')
        return
    new_tree = call('POST', '/repos/%s/git/trees' % repo, {'base_tree': call('GET', '/repos/%s/git/commits/%s' % (repo, parent))['tree']['sha'], 'tree': tree})
    commit = call('POST', '/repos/%s/git/commits' % repo, {'message': msg, 'tree': new_tree['sha'], 'parents': [parent]})
    call('PATCH', '/repos/%s/git/refs/heads/%s' % (repo, branch), {'sha': commit['sha'], 'force': False})
    print('commit %s (parent %s)' % (commit['sha'], parent))
    ok = True
    for f in files:
        rel = os.path.relpath(os.path.abspath(f), ROOT)
        got = call('GET', '/repos/%s/contents/%s?ref=%s' % (repo, rel, commit['sha']))
        remote = base64.b64decode(got['content']) if got.get('content') else call('GET', '/repos/%s/git/blobs/%s' % (repo, got['sha']))
        if isinstance(remote, dict):
            remote = base64.b64decode(remote['content'])
        same = remote == open(f, 'rb').read()
        ok &= same
        print('verify %s %s' % ('MATCH' if same else 'MISMATCH', rel))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
