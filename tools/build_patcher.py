"""Put the web patcher together from each cartridge's bundle, and optionally publish it.

    python tools/build_patcher.py x7-bundle.zip x5-bundle.zip
    python tools/build_patcher.py x7-bundle.zip x5-bundle.zip --publish

Amoleo-OS-GB and Amoleo-OS-GBA make the bundles. The site holds only the bytes
our patches change, never the stock menus. --publish replaces the gh-pages
branch on origin without touching the working tree; it refuses unless this repo
and every bundle were built from committed sources.
"""
from pathlib import Path
import argparse, json, os, shutil, subprocess, sys, tempfile, zipfile

root = Path(__file__).resolve().parents[1]
SOURCES = ['tools', 'patcher', 'shared', 'assets']


def git(*args, env=None):
    return subprocess.run(['git', *args], cwd=root, check=True, capture_output=True, text=True,
                          env=env).stdout.strip()


def publish(site):
    if not git('branch', '-r', '--contains', 'HEAD'):
        sys.exit('push this commit before publishing: the page links to its source')
    with tempfile.TemporaryDirectory() as temp:
        env = {**os.environ, 'GIT_INDEX_FILE': str(Path(temp) / 'index')}
        git('--work-tree', str(site), 'add', '-A', '-f', '.', env=env)
        tree = git('write-tree', env=env)
    parent = []
    if git('ls-remote', '--heads', 'origin', 'gh-pages'):
        git('fetch', 'origin', 'gh-pages')
        parent = ['-p', git('rev-parse', 'FETCH_HEAD')]
    commit = git('commit-tree', tree, *parent, '-m', 'Web patcher from ' + git('rev-parse', '--short', 'HEAD'))
    git('push', 'origin', commit + ':refs/heads/gh-pages')
    print('pushed gh-pages', commit[:7])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('bundles', type=Path, nargs='+', help='the cartridges\' bundle ZIPs')
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    site = root / 'work/patcher-site'
    shutil.rmtree(site, ignore_errors=True)
    site.mkdir(parents=True)
    for name in ('index.html', 'patch.js'):
        shutil.copy2(root / 'patcher' / name, site / name)
    for name in ('LICENSE', 'NOTICE.md'):
        shutil.copy2(root / name, site / name)
    (site / '.nojekyll').write_bytes(b'')
    carts = {}
    for path in args.bundles:
        with zipfile.ZipFile(path) as bundle:
            cart = json.loads(bundle.read('cart.json'))
            for extra in cart['files']:
                (site / extra['url']).write_bytes(bundle.read(extra['url']))
        carts[cart.pop('name')] = cart
    if set(carts) != {'x7', 'x5'}:
        sys.exit('the page needs one x7 and one x5 bundle')
    manifest = {'commit': git('rev-parse', 'HEAD'),
                'modified': bool(git('status', '--porcelain', '--', *SOURCES)) or any(c['modified'] for c in carts.values()),
                'carts': carts}
    (site / 'manifest.json').write_text(json.dumps(manifest, separators=(',', ':')), encoding='utf-8')
    print('built', site)
    if args.publish:
        if manifest['modified']:
            sys.exit('commit first: something was built from uncommitted sources')
        publish(site)


if __name__ == '__main__':
    main()
