"""check.py - EVERYTHING THAT MUST PASS BEFORE THIS REPO TAKES A COMMIT OR SENDS ONE TO GITHUB.

    python tools/check.py                    every pack, as it is on disk
    python tools/check.py --push A..B        the above, plus the commits about to be pushed (the pre-push hook)
    python tools/check.py --quote-words 30   the quote length that is flagged (default QUOTE_WORDS)

The rules (the plan, docs section 4; Code note HG, 2026-11-28):
  1. THE SCHEMA: tools/research_pack.schema.json, applied by tools/schema_check.py.
  2. EVERY ITEM HAS: a source with a link; a licence from ALLOWED_LICENCES; a credit line; the date it was written
     (`written.on`); and either its own date (`when`) or `no_date` saying why it has none.
  3. THE LICENCE GATE: only licences whose terms let them sit inside a CC BY-SA 4.0 collection and be reused under it.
     Non-commercial (NC) and no-derivatives (ND) items are refused. Of the two, NC is the one the law forces: an NC-SA
     adaptation must stay NC-SA (Creative Commons' compatible-licences page). An unmodified ND work may sit in a
     collection; leaving those out too is this repo's choice, so that every item here can be reused on one set of terms.
  4. QUOTES: the quoted words are not this repo's to licence. They are marked `short quotation`, credited to who said
     them, and flagged over QUOTE_WORDS words. That number is a setting, not a legal line: no US rule sets a word count
     for a fair quotation.
  5. NOTHING PERSONAL: tools/guard.py, on the files AND the commit messages being pushed.
  6. SECRETS AND SIZES: nothing shaped like a key or token; no file over MAX_BYTES (GitHub refuses over 100 MiB and
     warns over 50 MiB, docs read 2026-11-28).
Any failure: exit 1, nothing is pushed, and the reason is printed.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import schema_check  # noqa: E402

# Allowed, and why each is: public domain and CC0 carry no terms; CC BY items may be included in a BY-SA collection with
# credit; CC BY-SA 3.0 material may be adapted under 4.0 (CC, on Wikipedia's 2023 move to 4.0). Version 2.x is left out
# until somebody checks its terms; add it here with the reason, not by itself.
ALLOWED_LICENCES = ('public domain', 'CC0 1.0', 'CC BY 4.0', 'CC BY 3.0', 'CC BY-SA 4.0', 'CC BY-SA 3.0', 'short quotation')
QUOTE_WORDS = 25            # the plan's suggestion ("about 25 words"); a setting (--quote-words)
MAX_BYTES = 50 * 1024 * 1024
DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')

SECRET_SHAPES = [
    ('a private key', re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY')),
    ('a GitHub token', re.compile(r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}')),
    ('an Anthropic key', re.compile(r'\bsk-ant-[A-Za-z0-9_\-]{20,}')),
    ('an OpenAI key', re.compile(r'\bsk-(?:proj-)?[A-Za-z0-9]{32,}')),
    ('an AWS key', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('a Google API key', re.compile(r'\bAIza[0-9A-Za-z_\-]{35}\b')),
]


def item_problems(it: dict, quote_words: int = QUOTE_WORDS) -> list[str]:
    """What keeps one item out of this repo, in words. PURE."""
    out = []
    srcs = [s for s in it.get('sources') or [] if isinstance(s, dict) and str(s.get('url', '')).startswith(('http://', 'https://'))]
    if not srcs:
        out.append('no source with a link')
    lic = it.get('licence')
    if lic not in ALLOWED_LICENCES:
        out.append(f'licence {lic!r} is not one this repo takes' if lic else 'no licence')
    elif lic == 'short quotation' and it.get('kind') != 'quote':
        out.append('only a quote may be a short quotation')
    if not str(it.get('credit') or '').strip():
        out.append('no credit line')
    w = it.get('written')
    if not (isinstance(w, dict) and DATE.match(str(w.get('on', '')))):
        out.append('no date it was written (written.on)')
    if not it.get('when') and not it.get('no_date'):
        out.append('neither its own date (when) nor no_date')
    if it.get('kind') == 'quote':
        n = len(str(it.get('text', '')).split())
        if n > quote_words:
            out.append(f'a quote of {n} words (over {quote_words})')
    return out


def check_packs(files: list[Path], quote_words: int = QUOTE_WORDS) -> list[str]:
    bad = []
    for name, r in schema_check.check_packs(files).items():
        bad += [f'{name}: {e}' for e in r['errors']]
    for f in files:
        try:
            pack = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue                       # schema_check has said so
        for it in pack.get('items', []) if isinstance(pack, dict) else []:
            if isinstance(it, dict):
                bad += [f'{f.name}: {it.get("id")}: {p}' for p in item_problems(it, quote_words)]
    return bad


def git(*args) -> str:
    r = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout


def check_secrets(text_by_name: dict[str, str]) -> list[str]:
    return [f'{name}: what looks like {what}' for name, t in text_by_name.items()
            for what, pat in SECRET_SHAPES if pat.search(t)]


def check_sizes(paths: list[Path]) -> list[str]:
    return [f'{p.relative_to(ROOT)}: {p.stat().st_size / 1048576:.0f} MiB (over {MAX_BYTES // 1048576} MiB)'
            for p in paths if p.is_file() and p.stat().st_size > MAX_BYTES]


def push_checks(rng: str) -> list[str]:
    bad = []
    g = subprocess.run([sys.executable, str(HERE / 'guard.py'), '--push', rng], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if g.returncode != 0:
        bad += ['the name check: ' + l.strip() for l in g.stdout.splitlines() if l.strip() and not l.startswith('PASS')]
    files = [l for l in git('diff', '--name-only', '--diff-filter=AMR', *_range_base(rng)).splitlines() if l.strip()]
    texts = {f: (ROOT / f).read_text(encoding='utf-8', errors='replace') for f in files if (ROOT / f).is_file()}
    for sha in git('rev-list', *rng.split()).split():
        texts[f'message of {sha[:7]}'] = git('log', '-1', '--format=%B', sha)
    bad += check_secrets(texts)
    bad += check_sizes([ROOT / f for f in files])
    # The packs AS PUSHED (the newest commit), not as they are on disk: a fix left uncommitted must not pass a bad push.
    tip = git('rev-list', '-1', *rng.split()).strip()
    if tip:
        with tempfile.TemporaryDirectory() as tmp:
            out = []
            for name in git('ls-tree', '--name-only', tip, 'packs/').split():
                if name.endswith('.json'):
                    p = Path(tmp) / Path(name).name
                    p.write_text(git('show', f'{tip}:{name}'), encoding='utf-8')
                    out.append(p)
            bad += [f'as pushed: {b}' for b in check_packs(sorted(out))]
    return bad


def _range_base(rng: str) -> list[str]:
    """`old..new` diffs from old; a first push (`new --not --remotes`) diffs from the empty tree."""
    if '..' in rng:
        return [rng]
    empty_tree = '4b825dc642cb6eb9a060e54bf8d69288fbee4904'      # git's own id for the empty tree
    return [empty_tree, rng.split()[0]]


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    qw = QUOTE_WORDS
    if '--quote-words' in argv:
        qw = int(argv[argv.index('--quote-words') + 1])
    files = sorted((ROOT / 'packs').glob('*.json'))
    bad = check_packs(files, qw)
    bad += check_sizes([p for p in ROOT.rglob('*') if '.git' not in p.parts])
    if '--push' in argv:
        bad += push_checks(argv[argv.index('--push') + 1])
    if bad:
        print(f'STOPPED: {len(bad)} problem(s). Nothing was sent.')
        for b in bad[:60]:
            print('  ' + b)
        return 1
    print(f'ok: {len(files)} packs pass' + (', and the commits being pushed' if '--push' in argv else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
