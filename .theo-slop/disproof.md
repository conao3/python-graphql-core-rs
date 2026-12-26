# Independent review of d740b4b74b9a3f0bb61e075781c6af2349dfb1d8

Both findings in audit.json survived. Neither was disproved or vetoed.

## A1 survived on the two wide documents

At src/lib.rs:49-66 the first parse can fail, so simply deleting validation
would be unsafe. With an empty literal list, however, parseable borrows the
input and replace_literals copies the entire suffix from byte zero. The second
parse therefore sees identical bytes. Reuse the first successful AST only in
this case. An invalid document still fails at the first parse, including when
the scanner stopped at an unterminated string. With no string tokens the
printers produce no quoted placeholders for unmask to restore.

Keep format_query for anonymous and named subscriptions with variables.
Keep both passes for masked documents, including invalid escapes, exact float
spellings and multibyte block indentation. The minifier's token pass cannot
replace its grammar check. The malformed-query tests compare diagnostics.

I recomputed the 16 paired ratios in 10wh.md. Even dropping the most
favorable pair left geometric means of 1.806x and 1.875x. To check order
bias I also timed the locked release extension against a temporary optimized
PyO3 harness using the same dependencies, Rust 1.101.0 and Python 3.12.14.
It included the unchanged library, ran Source::new through black_box, parsed
once and used the original printers. The inputs were known to qualify, so
this isolates the path without measuring a production dispatch check.

Both 5,000-field outputs matched byte for byte before timing. I alternated
AB and BA for 16 pairs of five calls per workload using perf_counter_ns.
The lower endpoint is exp(mean(log(A/B)) - 2.13145 * sample_sd / 4).

| Function | Stage 1 mean | Stage 1 lower 95% | Repeat mean | Repeat lower 95% |
|---|---:|---:|---:|---:|
| parse | 1.857x | 1.652x | 2.036x | 1.992x |
| parse_schema | 1.921x | 1.701x | 1.931x | 1.896x |

No timing claim extends to small, invalid or masked inputs or minification.

## A2 survived as an upstream grammar bug

[GraphQL StringValue](https://spec.graphql.org/October2021/#sec-String-Value)
excludes line terminators, including lone CR, inside ordinary strings.
I passed Python strings directly to the release extension to avoid newline
conversion. The query argument and SDL description examples in audit.md
both reproduced. All three APIs emitted the raw CR. Substituting LF or CRLF
raised ValueError at 1:6 for both query functions and 1:1 for the schema.
The two-character escape \r survived unchanged. Inside triple quotes a lone
CR became LF in formatted output and remained CR in minified output.

The ordinary string loop at src/literals.rs:186-195 stops on LF alone.
The same rule in graphql-parser 0.4.1 src/tokenizer.rs:282-297 lets CR
through original-source validation, even for minification without masking.
Stopping the local scan alone cannot enforce the grammar. Existing invalid
literal tests exercise LF, while the block tests deliberately allow CR.
The README adopts upstream syntax. Track this upstream and preserve current
consumer behavior pending a decision on stricter validation.

## Compatibility and CI

All 21 baseline unittest methods passed. The stub matched api-surface.before.txt
byte for byte. Runtime exports and parameters matched sum_as_string(a, b),
parse(query), parse_schema(schema) and minify_query(query). README examples
use the three GraphQL calls. Tests also use keyword arguments and check
machine-size bounds and exact sums. Retain all four functions.

No test sleeps or cancellation victims were present. The separate ci-wins.md
lead is outside the two audit findings. CI.yml runs Clippy without an explicit
cache, but local artifact reuse omits hosted transfer and extraction costs.
Reject a workflow change on this evidence. No action lock update is needed.
