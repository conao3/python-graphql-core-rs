<p align="center"><img src="docs/assets/banner.png" alt="python-graphql-core-rs: Python binding to Rust&#x27;s graphql-parser that parses and formats GraphQL queries" width="880"></p>

<p align="center"><strong>Python binding to Rust's graphql-parser that parses and formats GraphQL queries</strong></p>

<p align="center"><a href="https://github.com/conao3/python-graphql-core-rs/actions/workflows/CI.yml"><img src="https://github.com/conao3/python-graphql-core-rs/actions/workflows/CI.yml/badge.svg?branch=master" alt="CI"></a> <a href="https://github.com/conao3/python-graphql-core-rs/releases"><img src="https://img.shields.io/github/v/tag/conao3/python-graphql-core-rs" alt="Latest tag"></a> <a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-graphql-core-rs" alt="License"></a> <a href="https://github.com/conao3/python-graphql-core-rs/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-graphql-core-rs?style=flat" alt="GitHub stars"></a></p>

<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#development">Development</a> | <a href="#license">License</a></p>

<h1>python-graphql-core-rs</h1>

Parse and format GraphQL queries and schemas from Python with the Rust [graphql-parser](https://crates.io/crates/graphql-parser) crate.

## Features

- Format executable documents (queries, mutations, subscriptions, and fragments)
- Format schemas written in GraphQL Schema Definition Language (SDL)
- Minify executable documents without rewriting string or number literals
- Native Python extension built with PyO3
- Supports Python 3.11+ (CPython and PyPy)

## Installation

### From Source

Requires [Rust](https://rustup.rs/). In an active Python virtual environment:

```bash
pip install maturin
maturin develop
```

## Usage

```python
import graphql_core_rs

# Parse a GraphQL query
query = """
query GetUser($id: ID!) {
    user(id: $id) {
        name
        email
    }
}
"""

print(graphql_core_rs.parse(query))
print(graphql_core_rs.minify_query(query))

schema = "type Query { greeting: String! }"
print(graphql_core_rs.parse_schema(schema))
```

All three functions take GraphQL source text as a Python string and return a string. Invalid syntax raises `ValueError` with the parser's diagnostic. They use the syntax supported by the upstream parser and don't execute operations or validate them against a schema.

`parse` and `parse_schema` use the upstream formatter and don't retain comments. `minify_query` removes comments and other ignored tokens while preserving literal spellings and the spaces needed to separate tokens.

## Development

Build and test the extension in an active Python virtual environment:

```bash
pip install -r requirements.txt
maturin develop
python -m unittest discover -s tests -v
```

Run with release optimizations:

```bash
maturin develop --release
```

## Release

Run the Release workflow from `master`:

```bash
gh workflow run release.yml --ref master -f version_bump=patch
```

The run bumps the version in `Cargo.toml` and `Cargo.lock`, pushes the version commit to `master` together with the annotated tag `v<version>`, builds the wheels and the sdist from that tag, publishes them to PyPI as `python-graphql-core-rs` with trusted publishing (environment `pypi`), and creates the GitHub Release.

## Requirements

- Python 3.11+
- Rust toolchain
- Maturin 1.15 or newer (before 2.0)

## License

Apache-2.0
