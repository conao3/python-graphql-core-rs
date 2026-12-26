mod literals;

use std::fmt::Display;

use graphql_parser::query::{Definition, Document, OperationDefinition, Query};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

use literals::Source;

fn syntax_error(error: impl Display) -> PyErr {
    PyValueError::new_err(error.to_string())
}

/// Return the exact sum of two unsigned machine-sized integers as a string.
#[pyfunction]
fn sum_as_string(a: usize, b: usize) -> String {
    // Widen before adding so valid operands never wrap or panic on overflow.
    ((a as u128) + (b as u128)).to_string()
}

/// Format an executable document whose literals print without loss.
fn format_query<'a>(document: Document<'a, &'a str>) -> String {
    let definitions: Vec<String> = document
        .definitions
        .into_iter()
        .map(|definition| match definition {
            // The upstream subscription printer drops the variables of anonymous
            // operations and the separators between variables. Subscriptions
            // share the query syntax, so print one and replace the keyword.
            Definition::Operation(OperationDefinition::Subscription(operation)) => {
                let query = Query {
                    position: operation.position,
                    name: operation.name,
                    variable_definitions: operation.variable_definitions,
                    directives: operation.directives,
                    selection_set: operation.selection_set,
                };
                query.to_string().replacen("query", "subscription", 1)
            }
            definition => definition.to_string(),
        })
        .collect();
    definitions.join("\n")
}

/// Parse a GraphQL executable document and return its formatted text.
#[pyfunction]
fn parse(query: &str) -> PyResult<String> {
    let source = Source::new(query);
    if !source.has_literals() {
        let document = graphql_parser::parse_query::<&str>(query).map_err(syntax_error)?;
        return Ok(format_query(document));
    }
    // Diagnostics come from the unmasked source.
    graphql_parser::parse_query::<&str>(&source.parseable()).map_err(syntax_error)?;
    let masked = source.masked();
    let document = graphql_parser::parse_query::<&str>(&masked).map_err(syntax_error)?;
    Ok(source.unmask(&format_query(document)))
}

/// Parse a GraphQL schema definition document and return its formatted text.
#[pyfunction]
fn parse_schema(schema: &str) -> PyResult<String> {
    let source = Source::new(schema);
    if !source.has_literals() {
        let document = graphql_parser::parse_schema::<&str>(schema).map_err(syntax_error)?;
        return Ok(document.to_string());
    }
    // Diagnostics come from the unmasked source.
    graphql_parser::parse_schema::<&str>(&source.parseable()).map_err(syntax_error)?;
    let masked = source.masked();
    let document = graphql_parser::parse_schema::<&str>(&masked).map_err(syntax_error)?;
    Ok(source.unmask(&document.to_string()))
}

/// Return a compact executable document without changing its literal tokens.
#[pyfunction]
fn minify_query(query: &str) -> PyResult<String> {
    // The upstream minifier only checks tokens. Parse first to reject malformed
    // documents and retain the same syntax diagnostics as parse().
    graphql_parser::parse_query::<&str>(&Source::new(query).parseable()).map_err(syntax_error)?;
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
