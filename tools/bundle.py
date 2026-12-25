"""A cartridge's patch, as its repo hands it to the web patcher: a ZIP holding cart.json
(the changed bytes, never the stock menu) and the files that go with it.

Used by tools/x7-menu/make_bundle.py (Amoleo-OS-GB), tools/make_bundle.py
(Amoleo-OS-GBA) and build_patcher.py here.
"""
import base64, hashlib, json, subprocess, zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def changed_runs(before, after):
    """(offset, bytes) for each stretch that differs. Gaps are never joined, so
    no unchanged byte of the stock menu gets into the site."""
    assert len(before) == len(after), 'the patch changes the file size'
    found, at = [], 0
    while at < len(after):
        if before[at] == after[at]:
            at += 1
            continue
        end = at
        while end < len(after) and before[end] != after[end]:
            end += 1
        found.append((at, after[at:end]))
        at = end
    return found


def encoded(runs):
    return [[at, base64.b64encode(data).decode()] for at, data in runs]


def write(out, name, cart, files, root, repo, sources):
    """files: {url in the site: bytes}. The source link is the commit built from."""
    def git(*args):
        return subprocess.run(['git', *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()
    commit = git('rev-parse', 'HEAD')
    cart = {**cart, 'name': name, 'commit': commit, 'source': f'{repo}/tree/{commit}',
            'modified': bool(git('status', '--porcelain', '--', *sources))}
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr('cart.json', json.dumps(cart, separators=(',', ':')))
        for url, data in files.items():
            bundle.writestr(url, data)
    print(name, len(cart['runs']), 'runs,', sum(len(base64.b64decode(d)) for _, d in cart['runs']), 'bytes ->', out)
