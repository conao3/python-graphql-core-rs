import struct
import unittest

import graphql_core_rs


class QueryTests(unittest.TestCase):
    def test_parse_formats_a_named_operation(self):
        query = "query GetBook($id: ID!) { book(id: $id) { title author } }"
        expected = (
            "query GetBook($id: ID!) {\n"
            "  book(id: $id) {\n"
            "    title\n"
            "    author\n"
            "  }\n"
            "}\n"
        )
        self.assertEqual(graphql_core_rs.parse(query=query), expected)
        self.assertEqual(graphql_core_rs.parse(expected), expected)

    def test_parse_formats_fragments_and_ignores_comments(self):
        query = "{ book { ...Details } } # comment\n fragment Details on Book { title }"
        expected = (
            "{\n"
            "  book {\n"
            "    ...Details\n"
            "  }\n"
            "}\n"
            "\n"
            "fragment Details on Book {\n"
            "  title\n"
            "}\n"
        )
        self.assertEqual(graphql_core_rs.parse(query), expected)

    def test_parse_formats_subscription_variables(self):
        for name in ("", " Watch"):
            with self.subTest(name=name):
                query = f"subscription{name}($id: ID!, $n: Int = 1) @live {{ book(id: $id, n: $n) {{ title }} }}"
                expected = (
                    f"subscription{name}($id: ID!, $n: Int = 1) @live {{\n"
                    "  book(id: $id, n: $n) {\n"
                    "    title\n"
                    "  }\n"
                    "}\n"
                )
                self.assertEqual(graphql_core_rs.parse(query), expected)
                self.assertEqual(graphql_core_rs.parse(expected), expected)

    def test_parse_limits_nesting(self):
        for depth in (60, 100_000):
            with self.subTest(depth=depth), self.assertRaisesRegex(
                ValueError, "Recursion limit exceeded"
            ):
                graphql_core_rs.parse("{a" * depth + "}" * depth)

    def test_parse_errors_are_value_errors_with_a_location(self):
        for query in ("", "# comment only", "{\n book(\n}", "{ title } trailing"):
            with self.subTest(query=query), self.assertRaisesRegex(
                ValueError, r"query parse error: Parse error at \d+:\d+"
            ):
                graphql_core_rs.parse(query)

    def test_parse_rejects_non_text(self):
        with self.assertRaises(TypeError):
            graphql_core_rs.parse(b"{ title }")


class LiteralTests(unittest.TestCase):
    def assert_formatted_argument(self, literal, expected):
        formatted = graphql_core_rs.parse(f"{{ note(text: {literal}) }}")
        self.assertEqual(formatted, f"{{\n  note(text: {expected})\n}}\n")
        self.assertEqual(graphql_core_rs.parse(formatted), formatted)

    def test_keeps_float_literals_as_written(self):
        for literal in ("1.0", "-0.0", "1e+30", "1.5E-3", "1e+400", "0.12345678901234567890"):
            with self.subTest(literal=literal):
                self.assert_formatted_argument(literal, literal)

    def test_keeps_quoted_strings_as_written(self):
        for literal in (
            r'""',
            r'"\b\f\n\r\t\/\\\""',
            r'"\u0010\u00e9"',
            '"\U0001f600 \u3000"',
            r'"line\n"',
            r'"\n  a\n  b"',
            '"0"',
            '"# not a comment"',
        ):
            with self.subTest(literal=literal):
                self.assert_formatted_argument(literal, literal)

    def test_quotes_single_line_block_strings(self):
        for literal, expected in (
            ('""""""', '""'),
            ('"""\n \t\n"""', '""'),
            ('"""\n  one\n"""', '"one"'),
            ('"""a \\d "b" \U0001f600"""', r'"a \\d \"b\" ' + '\U0001f600"'),
            ('"""a\x01\tb"""', r'"a\u0001\tb"'),
        ):
            with self.subTest(literal=literal):
                self.assert_formatted_argument(literal, expected)

    def test_indents_multiline_block_strings(self):
        for literal, lines in (
            ('"""\n a \U0001f600\n   b\n\n c\n"""', ("    a \U0001f600", "      b", "", "    c")),
            ('"""  a\r\n    b\r    c"""', ("      a", "    b", "    c")),
            (r'"""a \"""'+'\nb"""', (r'    a \"""', "    b")),
        ):
            with self.subTest(literal=literal):
                expected = "\n".join(('"""', *lines, '  """'))
                self.assert_formatted_argument(literal, expected)

    def test_accepts_block_strings_indented_with_multibyte_whitespace(self):
        block = '"""\n a\n\u3000b\n"""'
        query = f"{{ note(text: {block}) }}"
        self.assert_formatted_argument(block, '"""\n     a\n    \u3000b\n  """')
        self.assertEqual(graphql_core_rs.minify_query(query), f"{{note(text:{block})}}")
        self.assertEqual(
            graphql_core_rs.parse_schema(f"{block} scalar Date"),
            '"""\n   a\n  \u3000b\n"""\nscalar Date\n',
        )

    def test_schema_descriptions_and_defaults_keep_their_values(self):
        schema = '"""\nA \U0001f600\nB\n""" type T { "x\\by" f("""c\nd""" a: Float = 1.0): Int }'
        expected = (
            '"""\n  A \U0001f600\n  B\n"""\n'
            "type T {\n"
            '  "x\\by"\n'
            '  f("""\n    c\n    d\n  """ a: Float = 1.0): Int\n'
            "}\n"
        )
        self.assertEqual(graphql_core_rs.parse_schema(schema), expected)
        self.assertEqual(graphql_core_rs.parse_schema(expected), expected)

    def test_rejects_invalid_literals_with_their_source_location(self):
        for literal in (
            r'"\q"',
            r'"\u00"',
            r'"\ud800"',
            '"open',
            '"open\n"',
            '"""open',
            "1.",
            "01.0",
            "1.0.0",
        ):
            for function in (graphql_core_rs.parse, graphql_core_rs.minify_query):
                with (
                    self.subTest(literal=literal, function=function.__name__),
                    self.assertRaisesRegex(ValueError, r"Parse error at 1:\d+"),
                ):
                    function(f"{{ note(text: {literal}) }}")
        with self.assertRaisesRegex(ValueError, r"Parse error at 3:\d+"):
            graphql_core_rs.parse('{ a(x: """\n\u3000b\n""", y: ; ) }')


class SchemaTests(unittest.TestCase):
    def test_parse_schema_formats_types_and_extensions(self):
        schema = '''
            # A library API
            "Published books" type Query { book(id: ID!): Book }
            type Book { title: String! }
            extend type Book { author: String }
        '''
        expected = (
            '"Published books"\n'
            "type Query {\n"
            "  book(id: ID!): Book\n"
            "}\n"
            "\n"
            "type Book {\n"
            "  title: String!\n"
            "}\n"
            "\n"
            "extend type Book {\n"
            "  author: String\n"
            "}\n"
        )
        self.assertEqual(graphql_core_rs.parse_schema(schema=schema), expected)
        self.assertEqual(graphql_core_rs.parse_schema(expected), expected)

    def test_schema_and_query_syntax_are_distinct(self):
        with self.assertRaisesRegex(ValueError, r"schema parse error:"):
            graphql_core_rs.parse_schema("{ book { title } }")
        with self.assertRaisesRegex(ValueError, r"query parse error:"):
            graphql_core_rs.parse("type Query { title: String }")

    def test_invalid_schema_has_a_location(self):
        with self.assertRaisesRegex(ValueError, r"schema parse error: Parse error at \d+:\d+"):
            graphql_core_rs.parse_schema("type Query {\n title:\n}")


class MinifyQueryTests(unittest.TestCase):
    def test_removes_ignored_tokens_but_preserves_literal_tokens(self):
        query = r'''
            query Search($id: ID!) {
                book(id: $id, score: 1.25e+1, text: "#a, b\"c") {
                    title, author  # field selection
                }
            }
        '''
        expected = r'query Search($id:ID!){book(id:$id score:1.25e+1 text:"#a, b\"c"){title author}}'
        compact = graphql_core_rs.minify_query(query=query)
        self.assertEqual(compact, expected)
        self.assertEqual(graphql_core_rs.minify_query(compact), compact)
        self.assertEqual(graphql_core_rs.parse(compact), graphql_core_rs.parse(query))

    def test_keeps_block_string_whitespace_and_comment_characters(self):
        literal = '"""first line\n# not a comment,\nlast line"""'
        query = f"{{ note(text: {literal}) }} # removed"
        self.assertEqual(graphql_core_rs.minify_query(query), f"{{note(text:{literal})}}")

    def test_rejects_lexically_or_syntactically_invalid_queries(self):
        for query in ("", "{ book; }", "query GetBook(", "{ book } trailing"):
            with self.subTest(query=query):
                with self.assertRaises(ValueError) as formatted:
                    graphql_core_rs.parse(query)
                with self.assertRaises(ValueError) as minified:
                    graphql_core_rs.minify_query(query)
                self.assertEqual(str(minified.exception), str(formatted.exception))


class SumTests(unittest.TestCase):
    def test_returns_exact_sum_for_valid_operands(self):
        largest = (1 << (8 * struct.calcsize("P"))) - 1
        for a, b in ((0, 0), (20, 22), (largest, 0), (largest, 1), (largest, largest)):
            with self.subTest(a=a, b=b):
                self.assertEqual(graphql_core_rs.sum_as_string(a=a, b=b), str(a + b))

    def test_operands_still_have_unsigned_machine_size_bounds(self):
        upper_bound = 1 << (8 * struct.calcsize("P"))
        for operand in (-1, upper_bound):
            with self.subTest(operand=operand), self.assertRaises(OverflowError):
                graphql_core_rs.sum_as_string(operand, 1)


if __name__ == "__main__":
    unittest.main()
