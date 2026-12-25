# Grep

A version of `grep` written in Python with its own regular expression engine. It does not use the `re` module.

## Supported patterns

| Pattern | Matches |
|---|---|
| `\d` `\w` | a digit, a word character |
| `.` | any character |
| `[abc]` `[^abc]` `[a-z]` | character groups and ranges |
| `^` `$` | start and end of the line |
| `+` `*` `?` | one or more, zero or more, optional |
| `{n}` `{n,}` `{,m}` `{n,m}` | a number of repetitions |
| `(cat\|dog)` | groups and alternatives |
| `\1` `\2` | the text matched by an earlier group |

## Usage

No packages are needed.

```bash
echo "3 cats" | python3 main.py -E "\d cats?"
python3 main.py -E "def \w+" main.py
python3 main.py -r -E "import" .
echo "a1 b2" | python3 main.py -o -E "\w\d"
```

## Options

* `-E`: the pattern to search for
* `-r`: search inside folders
* `-o`: print only the matched text
* `--color`: `always`, `auto` or `never`

The exit code is 0 when a line matches and 1 when nothing matches.

## How it works

The pattern is parsed into a list of items. The engine then follows every possible match position at the same time and keeps the longest match.
