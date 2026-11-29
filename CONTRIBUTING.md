# Contributing

Thank you. Everything here is checked before it is committed and again before it is pushed (`tools/check.py`).

## Once per clone

    git config core.hooksPath tools/hooks

## The rules (each one is checked)

1. **Every item has a source with a link** (`sources[].url`), where the claim can be checked.
2. **Every item has a licence and a credit line** (`licence`, `credit`). Allowed: `public domain`, `CC0 1.0`,
   `CC BY 4.0`, `CC BY 3.0`, `CC BY-SA 4.0`, `CC BY-SA 3.0`, and `short quotation` for a quote. Anything
   non-commercial (NC) or no-derivatives (ND) is refused.
3. **Write facts in your own words**, and cite the source; do not paste a source's sentences.
4. **Quotes stay short** (over 25 words is flagged; `tools/check.py --quote-words` changes the number) and name who
   said them, and where and when if known.
5. **Every item says when it was written** (`written.on`, a date), **and when the thing itself was**: `when` (a date or
   span, with its precision), or `no_date` (`timeless` or `not yet dated`).
6. **Nothing personal.** No names, details or records of any private person, in a file or in a commit message.
   `tools/guard.py` refuses a commit or push that holds one.
7. **No media files.** Pictures are catalogue entries (a link, a licence, a credit), never the image. No file over 50 MB.

## Running the checks yourself

    python tools/check.py
    python -m unittest discover -s tools
