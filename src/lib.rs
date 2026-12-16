use std::fmt::Display;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

fn syntax_error(error: impl Display) -> PyErr {
    PyValueError::new_err(error.to_string())
}

/// Return the exact sum of two unsigned machine-sized integers as a string.
#[pyfunction]
fn sum_as_string(a: usize, b: usize) -> String {
    // Widen before adding so valid operands never wrap or panic on overflow.
    ((a as u128) + (b as u128)).to_string()
}

/// Parse a GraphQL executable document and return its formatted text.
#[pyfunction]
fn parse(query: &str) -> PyResult<String> {
    let document = graphql_parser::parse_query::<&str>(query).map_err(syntax_error)?;
    Ok(document.to_string())
}

/// Parse a GraphQL schema definition document and return its formatted text.
#[pyfunction]
fn parse_schema(schema: &str) -> PyResult<String> {
    let document = graphql_parser::parse_schema::<&str>(schema).map_err(syntax_error)?;
    Ok(document.to_string())
}

/// Return a compact executable document without changing its literal tokens.
#[pyfunction]
fn minify_query(query: &str) -> PyResult<String> {
    // The upstream minifier only checks tokens. Parse first to reject malformed
    // documents and retain the same syntax diagnostics as parse().
    graphql_parser::parse_query::<&str>(query).map_err(syntax_error)?;
    graphql_parser::minify_query(query.to_owned()).map_err(syntax_error)
}

/// Parse and format GraphQL documents.
#[pymodule]
fn graphql_core_rs(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(sum_as_string, m)?)?;
    m.add_function(wrap_pyfunction!(parse, m)?)?;
    m.add_function(wrap_pyfunction!(parse_schema, m)?)?;
    m.add_function(wrap_pyfunction!(minify_query, m)?)?;
    Ok(())
}
