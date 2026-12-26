# Stage 1 review

The full review covers the five files in `audit.json`. The baseline has 21 unittest methods and four public functions. Runtime names and parameter lists match `api-surface.before.txt`. Both findings require independent review before any production edits.

## A1. Two ASTs for the same input

In `src/lib.rs:49-66`, both formatters discard the validation result and parse a masked copy. When `Source.literals` is empty, `parseable()` borrows the original, `masked()` copies it unchanged and `unmask()` copies the formatted text. Integer arguments still qualify. See `10wh.md` for timings and scope.

Keep original-source validation for masked inputs. For example, replacing an invalid escape with an index could hide a syntax error. Keep validation in `minify_query` because the upstream minifier only tokenizes. Keep the subscription printer workaround because the upstream printer loses anonymous variables and separators.

## A2. Raw carriage returns pass quoted-string validation

GraphQL [StringValue](https://spec.graphql.org/October2021/#sec-String-Value) excludes both CR and LF from ordinary quoted strings. The scanner at `src/literals.rs:189` stops only on LF. The upstream graphql-parser 0.4.1 tokenizer also accepts CR, so changing the scanner alone would leave validation incomplete. The README scopes syntax support to the upstream parser. Treat this as an upstream compatibility issue.

```python
import unittest
import graphql_core_rs as g

for fn, text in [(g.parse, '{x(a:"a\rb")}'),
                 (g.minify_query, '{x(a:"a\rb")}'),
                 (g.parse_schema, '"a\rb" scalar X')]:
    assert "\r" in fn(text)
    with unittest.TestCase().assertRaises(ValueError):
        fn(text.replace("\r", "\n"))
```

The existing invalid-literal cases cover LF. A regression test should distinguish raw CR from a legal escaped carriage return and from block-string line breaks.

## Test and cleanup checks

Every test has an observable output, exception or round-trip check. The literal helper checks exact output and idempotence. No unconditional passes, fixed sleeps, dead paths, redundant wrappers or comments that merely restate code were identified. The exported sum function has a stub and overflow tests. Its unrelated purpose alone does not establish that it is unused.
