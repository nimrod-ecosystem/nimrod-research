"""seed_from_site.py - FILL packs/ FROM THE NIMROD SITE'S OWN RESEARCH PACKS (the plan, section 5.1; Code note HG).

    python tools/seed_from_site.py ../Nimrod/web/client/research          write packs/, print what was held back
    python tools/seed_from_site.py ../Nimrod/web/client/research --dry    print only

Only VERIFIED items come over (the plan: "the existing verified packs"). Each gets what this repo requires and the site's
packs did not carry:
  * licence and credit. A fact is in Nimrod's own words with its sources cited (plain facts are not copyrightable in the
    US, Feist v. Rural, 1991), so it is CC BY-SA 4.0, credited to Nimrod research. A quote is the speaker's words: a
    `short quotation`, credited to the speaker, the work and the year. A word built on Open English WordNet (CC BY 4.0)
    says so in its credit.
  * no_date "not yet dated" where the item has no `when`: honest about a history fact whose date nobody has written yet,
    rather than calling everything timeless.
Then every item is put through tools/check.py's rules; one that fails stays out, and is printed with the reason. Fields
are otherwise copied as they are (the site repo already publishes them).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import item_problems  # noqa: E402

OUT = HERE.parent / 'packs'
OUR_CREDIT = 'Nimrod research (nimrod-research), in its own words from the sources listed'


def dressed(it: dict) -> dict:
    """The item with the licence, credit and date fields this repo requires. PURE."""
    it = dict(it)
    k = it.get('kind')
    if k == 'quote':
        it.setdefault('licence', 'short quotation')
        bits = [str(it.get(x) or '').strip() for x in ('speaker', 'work', 'year')]
        it.setdefault('credit', ', '.join(b for b in bits if b))
    else:
        it.setdefault('licence', 'CC BY-SA 4.0')
        wordnet = any('en-word.net' in str(s.get('url', '')) for s in it.get('sources') or [] if isinstance(s, dict))
        it.setdefault('credit', OUR_CREDIT + ('; based on Open English WordNet (CC BY 4.0)' if wordnet else ''))
    if not it.get('when'):
        it.setdefault('no_date', 'not yet dated')
    return it


def seed(site: Path, write: bool = True) -> tuple[dict[str, int], list[str]]:
    taken, held = {}, []
    for f in sorted(site.glob('*.json')):
        if f.name == 'index.json':
            continue
        pack = json.loads(f.read_text(encoding='utf-8'))
        keep = []
        for it in pack.get('items', []):
            if it.get('status') != 'verified':
                held.append(f'{f.name}: {it.get("id")}: not verified ({it.get("status")})')
                continue
            d = dressed(it)
            probs = item_problems(d)
            if probs:
                held.append(f'{f.name}: {d.get("id")}: ' + '; '.join(probs))
            else:
                keep.append(d)
        if keep:
            head = {k: v for k, v in pack.items() if k != 'items'}
            head['from'] = 'the Nimrod site, web/client/research'
            taken[f.name] = len(keep)
            if write:
                OUT.mkdir(exist_ok=True)
                (OUT / f.name).write_text(json.dumps({**head, 'items': keep}, indent=1, ensure_ascii=False) + '\n',
                                          encoding='utf-8', newline='\n')
    return taken, held


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    site = Path(argv[0]) if argv and not argv[0].startswith('--') else HERE.parent.parent / 'Nimrod' / 'web' / 'client' / 'research'
    taken, held = seed(site, write='--dry' not in argv)
    print(f'{sum(taken.values())} items in {len(taken)} packs')
    by_reason: dict[str, int] = {}
    for h in held:
        r = h.split(': ', 2)[-1]
        by_reason[r] = by_reason.get(r, 0) + 1
    print(f'{len(held)} held back:')
    for r, n in sorted(by_reason.items(), key=lambda x: -x[1]):
        print(f'  {n:4}  {r}')
    for h in held:
        if 'not verified' not in h:
            print('  ' + h)
    return 0


if __name__ == '__main__':
    sys.exit(main())
