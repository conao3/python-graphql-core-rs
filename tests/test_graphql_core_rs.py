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

    def test_parse_errors_are_value_errors_with_a_location(self):
        for query in ("", "# comment only", "{\n book(\n}", "{ title } trailing"):
            with self.subTest(query=query), self.assertRaisesRegex(
                ValueError, r"query parse error: Parse error at \d+:\d+"
            ):
                graphql_core_rs.parse(query)

    def test_parse_rejects_non_text(self):
        with self.assertRaises(TypeError):
            graphql_core_rs.parse(b"{ title }")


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
