//! Lossless string and float literals around the upstream parser and formatter.
//!
//! `graphql-parser` decodes literals into Rust values and prints them back,
//! which alters some strings and floats, and it panics on block strings indented
//! with multi-byte whitespace. This module hides literals from the formatter
//! behind numbered placeholders and renders them from their source text.

use std::borrow::Cow;

const INDENT: usize = 2;
const BLOCK_QUOTE: &str = "\"\"\"";
const ESCAPED_BLOCK_QUOTE: &str = "\\\"\"\"";

#[derive(Clone, Copy)]
enum Literal<'a> {
    /// A quoted string or a float, kept exactly as written.
    Verbatim(&'a str),
    /// The text between the delimiters of a block string.
    Block(&'a str),
}

/// A GraphQL source split into literals and the text around them.
pub struct Source<'a> {
    text: &'a str,
    /// Literals with their byte ranges, delimiters included.
    literals: Vec<(usize, usize, Literal<'a>)>,
}

impl<'a> Source<'a> {
    /// Locate the string and float literals with the token boundaries used by
    /// the upstream tokenizer. Scanning stops at an unterminated string, which
    /// the parser then reports.
    pub fn new(text: &'a str) -> Self {
        let bytes = text.as_bytes();
        let mut literals = Vec::new();
        let mut at = 0;
        while at < bytes.len() {
            let rest = &text[at..];
            let end = at
                + match bytes[at] {
                    b'#' => rest.find(['\n', '\r']).unwrap_or(rest.len()),
                    b'"' => {
                        let Some((len, literal)) = string_literal(rest) else {
                            break;
                        };
                        literals.push((at, at + len, literal));
                        len
                    }
                    b'-' | b'0'..=b'9' => {
                        let len = rest.find(ends_number).unwrap_or(rest.len());
                        let number = &rest[..len];
                        if number.contains(['.', 'e', 'E']) {
                            literals.push((at, at + len, Literal::Verbatim(number)));
                        }
                        len
                    }
                    b'_' | b'a'..=b'z' | b'A'..=b'Z' => rest
                        .find(|c: char| c != '_' && !c.is_ascii_alphanumeric())
                        .unwrap_or(rest.len()),
                    _ => rest.chars().next().map_or(1, char::len_utf8),
                };
            at = end;
        }
        Self { text, literals }
    }

    /// Whether masking changes the source. Without literals the masked source is
    /// the source itself, so a single parse both validates and formats it.
    pub fn has_literals(&self) -> bool {
        !self.literals.is_empty()
    }

    /// Return the source with a block string content that upstream can decode.
    ///
    /// Only non-ASCII whitespace inside block strings is replaced, one character
    /// for one, so syntax and diagnostic positions are those of the source.
    pub fn parseable(&self) -> Cow<'a, str> {
        let multibyte_space = |c: char| c.is_whitespace() && !c.is_ascii();
        let needs_rewrite = |literal: &Literal| matches!(literal, Literal::Block(content) if content.contains(multibyte_space));
        if !self.literals.iter().any(|(.., l)| needs_rewrite(l)) {
            return Cow::Borrowed(self.text);
        }
        Cow::Owned(self.replace_literals(|_, raw, literal, out| {
            if needs_rewrite(&literal) {
                out.push_str(&raw.replace(multibyte_space, " "));
            } else {
                out.push_str(raw);
            }
        }))
    }

    /// Return the source with each literal replaced by its quoted index.
    pub fn masked(&self) -> String {
        self.replace_literals(|index, _, _, out| {
            out.push('"');
            out.push_str(&index.to_string());
            out.push('"');
        })
    }

    /// Put the literals back into the formatted text of the masked source.
    ///
    /// Every string of the masked source is a placeholder, so double quotes in
    /// `formatted` only delimit literal indexes.
    pub fn unmask(&self, formatted: &str) -> String {
        let mut out = String::with_capacity(self.text.len() + formatted.len());
        let mut indent = 0;
        for (position, part) in formatted.split('"').enumerate() {
            if position % 2 == 1 {
                let index: usize = part.parse().expect("placeholder is an index");
                self.literals[index].2.render(indent, &mut out);
                continue;
            }
            if let Some(newline) = part.rfind('\n') {
                let line = &part[newline + 1..];
                indent = line.len() - line.trim_start_matches(' ').len();
            }
            out.push_str(part);
        }
        out
    }

    fn replace_literals(&self, write: impl Fn(usize, &str, Literal, &mut String)) -> String {
        let mut out = String::with_capacity(self.text.len());
        let mut copied = 0;
        for (index, &(start, end, literal)) in self.literals.iter().enumerate() {
            out.push_str(&self.text[copied..start]);
            write(index, &self.text[start..end], literal, &mut out);
            copied = end;
        }
        out.push_str(&self.text[copied..]);
        out
    }
}

impl Literal<'_> {
    fn render(self, indent: usize, out: &mut String) {
        let content = match self {
            Self::Verbatim(raw) => return out.push_str(raw),
            Self::Block(content) => content,
        };
        let lines = block_lines(content);
        if lines.len() < 2 {
            return write_quoted(lines.first().map_or("", String::as_str), out);
        }
        out.push_str(BLOCK_QUOTE);
        out.push('\n');
        for line in lines {
            if !line.is_empty() {
                push_spaces(indent + INDENT, out);
                out.push_str(&line.replace(BLOCK_QUOTE, ESCAPED_BLOCK_QUOTE));
            }
            out.push('\n');
        }
        push_spaces(indent, out);
        out.push_str(BLOCK_QUOTE);
    }
}

fn ends_number(c: char) -> bool {
    matches!(
        c,
        ' ' | '\n'
            | '\r'
            | '\t'
            | ','
            | '#'
            | '!'
            | '$'
            | ':'
            | '='
            | '@'
            | '|'
            | '&'
            | '('
            | ')'
            | '['
            | ']'
            | '{'
            | '}'
    )
}

/// Return the byte length and the literal of the string at the start of `text`.
fn string_literal(text: &str) -> Option<(usize, Literal<'_>)> {
    if let Some(tail) = text.strip_prefix(BLOCK_QUOTE) {
        let (end, _) = tail
            .match_indices(BLOCK_QUOTE)
            .find(|&(end, _)| !tail[..end].ends_with('\\'))?;
        return Some((end + 2 * BLOCK_QUOTE.len(), Literal::Block(&tail[..end])));
    }
    let mut escaped = false;
    for (index, byte) in text.bytes().enumerate().skip(1) {
        match byte {
            b'\n' => return None,
            b'"' if !escaped => {
                let len = index + 1;
                return Some((len, Literal::Verbatim(&text[..len])));
            }
            _ => escaped = !escaped && byte == b'\\',
        }
    }
    None
}

/// Return the lines of a block string value as the specification defines it:
/// <https://spec.graphql.org/October2021/#BlockStringValue()>.
fn block_lines(content: &str) -> Vec<String> {
    let normalized = content.replace("\r\n", "\n");
    let lines: Vec<&str> = normalized.split(['\n', '\r']).collect();
    let indent_of = |line: &str| line.len() - line.trim_start_matches([' ', '\t']).len();
    let is_blank = |line: &str| indent_of(line) == line.len();

    let Some(first) = lines.iter().position(|line| !is_blank(line)) else {
        return Vec::new();
    };
    let last = lines
        .iter()
        .rposition(|line| !is_blank(line))
        .unwrap_or(first);
    let common_indent = lines[1..]
        .iter()
        .filter(|line| !is_blank(line))
        .map(|line| indent_of(line))
        .min()
        .unwrap_or(0);

    (first..=last)
        .map(|index| {
            let removed = if index == 0 { 0 } else { common_indent };
            lines[index]
                .get(removed..)
                .unwrap_or("")
                .replace(ESCAPED_BLOCK_QUOTE, BLOCK_QUOTE)
        })
        .collect()
}

fn write_quoted(value: &str, out: &mut String) {
    out.push('"');
    for c in value.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\t' => out.push_str("\\t"),
            '\0'..='\u{1F}' | '\u{7F}' => out.push_str(&format!("\\u{:04X}", c as u32)),
            _ => out.push(c),
        }
    }
    out.push('"');
}

fn push_spaces(count: usize, out: &mut String) {
    out.extend(std::iter::repeat_n(' ', count));
}
