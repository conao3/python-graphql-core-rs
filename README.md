<p align="center"><img src="docs/assets/banner.png" alt="graphql-core-rs: Python binding to Rust&#x27;s graphql-parser that parses and formats GraphQL queries" width="880"></p>
<p align="center"><strong>Python binding to Rust's graphql-parser that parses and formats GraphQL queries</strong></p>
<p align="center"><a href="https://github.com/conao3/python-graphql-core-rs/actions/workflows/CI.yml"><img src="https://github.com/conao3/python-graphql-core-rs/actions/workflows/CI.yml/badge.svg?branch=master" alt="CI"></a> <a href="https://github.com/conao3/python-graphql-core-rs/releases"><img src="https://img.shields.io/github/v/tag/conao3/python-graphql-core-rs" alt="Latest tag"></a> <a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-graphql-core-rs" alt="License"></a> <a href="https://github.com/conao3/python-graphql-core-rs/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-graphql-core-rs?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#quick-start">Quick Start</a> | <a href="#api-reference">API Reference</a> | <a href="#known-limits">Known Limits</a> | <a href="#development">Development</a> | <a href="#license">License</a></p>
<h1>graphql-core-rs</h1>

Parsing, formatting, and minifying GraphQL documents in pure Python adds avoidable overhead in services and build tools that process high volumes of queries. `graphql-core-rs` wraps Rust's `graphql-parser` (0.4.1) via PyO3 0.30.1 (`abi3-py311`) and `maturin`, supporting Python 3.11+ on both CPython and PyPy.

## Quick Start

Install from PyPI:

```bash
pip install python-graphql-core-rs
```

Parse, format, and minify GraphQL queries and SDL schemas:

```python
import graphql_core_rs

formatted = graphql_core_rs.parse("query { user(id: 1) { name } }")
print(formatted)
# query {
#   user(id: 1) {
#     name
#   }
# }

minified = graphql_core_rs.minify_query(formatted)
print(minified)
# query{user(id:1){name}}

schema = graphql_core_rs.parse_schema("type Query { user(id: ID!): String }")
print(schema)
```

## API Reference

All functions accept a `str`, return a `str`, and raise `ValueError` on invalid GraphQL syntax:

| Function | Behavior |
| --- | --- |
| `parse(source)` | Parses and pretty-prints an executable GraphQL document |
| `parse_schema(source)` | Parses and pretty-prints a GraphQL SDL schema |
| `minify_query(source)` | Removes insignificant whitespace while preserving literal spelling for strings and numbers |

## Known Limits

Behavior inherited from upstream `graphql-parser`:

- Maximum nesting depth of 50 levels
- 64-bit integer range for integer literals
- Rejects unsigned exponents such as `1e9` (use `1e+9`) and surrogate pair escapes
- `parse` and `parse_schema` drop comments and sort input-object fields; `minify_query` preserves literal spelling

## Development

Build and install locally with `maturin`:

```bash
pip install maturin
maturin develop
```

## License

Licensed under the [Apache-2.0](LICENSE) license.
