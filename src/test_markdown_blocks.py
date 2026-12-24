import unittest

from htmlnode import LeafNode, ParentNode
from markdown_blocks import (
    BlockType,
    block_to_block_type,
    extract_title,
    markdown_to_blocks,
    markdown_to_html_node,
)


class TestExtractTitle(unittest.TestCase):
    def test_simple_title(self):
        self.assertEqual(extract_title("# Hello"), "Hello")

    def test_strips_whitespace_and_keeps_hashes_in_title(self):
        self.assertEqual(extract_title("\n#   Learning C#   \n"), "Learning C#")

    def test_first_h1_after_other_content(self):
        markdown = "## Introduction\n\nSome text.\n\n# First\n\n# Second"
        self.assertEqual(extract_title(markdown), "First")

    def test_ignores_heading_inside_code(self):
        markdown = "```\n# A comment\n```\n\n# Real title"
        self.assertEqual(extract_title(markdown), "Real title")

    def test_missing_title(self):
        for markdown in ("", "## Subtitle", "Text # Heading", "#  ", "#No space"):
            with self.subTest(markdown=markdown):
                with self.assertRaisesRegex(ValueError, "h1"):
                    extract_title(markdown)


class TestMarkdownToBlocks(unittest.TestCase):
    def test_markdown_to_blocks(self):
        markdown = """
This is **bolded** paragraph

This is another paragraph with _italic_ text and `code` here
This is the same paragraph on a new line

- This is a list
- with items
"""
        self.assertEqual(
            markdown_to_blocks(markdown),
            [
                "This is **bolded** paragraph",
                "This is another paragraph with _italic_ text and `code` here\n"
                "This is the same paragraph on a new line",
                "- This is a list\n- with items",
            ],
        )

    def test_strips_whitespace_around_each_block(self):
        markdown = "  # Heading  \n\n\tA paragraph.  \n\n  - First\n- Second\t"
        self.assertEqual(
            markdown_to_blocks(markdown),
            ["# Heading", "A paragraph.", "- First\n- Second"],
        )

    def test_skips_empty_blocks(self):
        markdown = "\n\nFirst\n\n\n\n\nSecond\n\n  \t\n\nThird\n\n"
        self.assertEqual(markdown_to_blocks(markdown), ["First", "Second", "Third"])

    def test_preserves_internal_whitespace(self):
        markdown = "First line  \n    indented line\nLast line"
        self.assertEqual(markdown_to_blocks(markdown), [markdown])

    def test_empty_or_whitespace_only_document(self):
        for markdown in ("", "  \t ", "\n\n\n", "  \n\n\t\n\n  "):
            with self.subTest(markdown=markdown):
                self.assertEqual(markdown_to_blocks(markdown), [])


class TestBlockToBlockType(unittest.TestCase):
    def test_paragraph(self):
        block = "A **bold** word and some `code`.\nStill the same paragraph."
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_heading_levels(self):
        for level in range(1, 7):
            with self.subTest(level=level):
                block = "#" * level + " Heading"
                self.assertEqual(block_to_block_type(block), BlockType.HEADING)

    def test_invalid_headings(self):
        for block in ("####### Too deep", "#No space", "##\tTab", "###", "Text # Title"):
            with self.subTest(block=block):
                self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_code_with_markdown_inside(self):
        block = "```\n# A comment\nprint('hello')\n```"
        self.assertEqual(block_to_block_type(block), BlockType.CODE)

    def test_code_requires_two_standalone_fences(self):
        for block in (
            "```",
            "```inline```",
            "```\nunfinished",
            "no opening fence\n```",
            "```python\nprint(1)\n```",
            "```\nprint(1)```",
        ):
            with self.subTest(block=block):
                self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_quote_with_and_without_spaces(self):
        block = "> First line\n>Second line\n> Third line"
        self.assertEqual(block_to_block_type(block), BlockType.QUOTE)

    def test_quote_requires_marker_on_every_line(self):
        block = "> First\nMissing marker\n> Third"
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_unordered_list(self):
        block = "- First\n- Second\n- Third"
        self.assertEqual(block_to_block_type(block), BlockType.UNORDERED_LIST)

    def test_invalid_unordered_lists(self):
        for block in ("- First\n-No space", "- First\nSecond", "* First\n* Second"):
            with self.subTest(block=block):
                self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_ordered_list_reaches_double_digits(self):
        block = "\n".join(f"{i}. Item" for i in range(1, 12))
        self.assertEqual(block_to_block_type(block), BlockType.ORDERED_LIST)

    def test_invalid_ordered_lists(self):
        for block in (
            "0. Zero\n1. One",
            "2. Second",
            "1. First\n3. Skipped",
            "1. First\n1. Repeated",
            "1. First\n2.No space",
            "1. First\n2) Wrong punctuation",
            "1. First\n- Mixed",
        ):
            with self.subTest(block=block):
                self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_single_line_blocks(self):
        for block, expected in (
            (">Quote", BlockType.QUOTE),
            ("- Item", BlockType.UNORDERED_LIST),
            ("1. Item", BlockType.ORDERED_LIST),
        ):
            with self.subTest(block=block):
                self.assertEqual(block_to_block_type(block), expected)


class TestMarkdownToHTMLNode(unittest.TestCase):
    def test_paragraphs(self):
        markdown = """
This is **bolded** paragraph
text in a p
tag here

This is another paragraph with _italic_ text and `code` here

"""
        self.assertEqual(
            markdown_to_html_node(markdown).to_html(),
            "<div><p>This is <b>bolded</b> paragraph text in a p tag here</p>"
            "<p>This is another paragraph with <i>italic</i> text and "
            "<code>code</code> here</p></div>",
        )

    def test_codeblock(self):
        markdown = """
```
This is text that _should_ remain
the **same** even with inline stuff
```
"""
        self.assertEqual(
            markdown_to_html_node(markdown).to_html(),
            "<div><pre><code>This is text that _should_ remain\n"
            "the **same** even with inline stuff\n</code></pre></div>",
        )

    def test_code_preserves_blank_lines_and_indentation(self):
        code = "    [example](/url)\n\n    `literal` and **unmatched\n"
        markdown = f"Before\n\n```\n{code}```\n\nAfter"
        self.assertEqual(
            markdown_to_html_node(markdown).to_html(),
            f"<div><p>Before</p><pre><code>{code}</code></pre><p>After</p></div>",
        )

    def test_heading_levels_with_inline_formatting(self):
        for level in range(1, 7):
            with self.subTest(level=level):
                markdown = "#" * level + " A **title**"
                self.assertEqual(
                    markdown_to_html_node(markdown).to_html(),
                    f"<div><h{level}>A <b>title</b></h{level}></div>",
                )

    def test_quote_with_optional_spaces(self):
        markdown = "> Read the\n>_next_ line."
        self.assertEqual(
            markdown_to_html_node(markdown).to_html(),
            "<div><blockquote>Read the <i>next</i> line.</blockquote></div>",
        )

    def test_empty_quote(self):
        self.assertEqual(
            markdown_to_html_node(">").to_html(),
            "<div><blockquote></blockquote></div>",
        )

    def test_unordered_list(self):
        markdown = "- **Start** here\n- Read [the docs](/docs)"
        self.assertEqual(
            markdown_to_html_node(markdown).to_html(),
            "<div><ul><li><b>Start</b> here</li>"
            '<li>Read <a href="/docs">the docs</a></li></ul></div>',
        )

    def test_ordered_list_with_double_digits(self):
        markdown = "\n".join(f"{i}. Item `{i}`" for i in range(1, 11))
        items = "".join(f"<li>Item <code>{i}</code></li>" for i in range(1, 11))
        self.assertEqual(
            markdown_to_html_node(markdown).to_html(), f"<div><ol>{items}</ol></div>"
        )

    def test_document_tree_preserves_block_order_and_image_attributes(self):
        markdown = (
            "# Photos\n\nSee ![Fox](/fox.png)\n\n> A quote\n\n"
            "- Item\n\n1. Step\n\n```\nexample\n```"
        )
        root = markdown_to_html_node(markdown)
        self.assertIsInstance(root, ParentNode)
        self.assertEqual(root.tag, "div")
        self.assertEqual(
            [child.tag for child in root.children],
            ["h1", "p", "blockquote", "ul", "ol", "pre"],
        )
        image = root.children[1].children[1]
        self.assertIsInstance(image, LeafNode)
        self.assertEqual(image.tag, "img")
        self.assertEqual(image.props, {"src": "/fox.png", "alt": "Fox"})

    def test_empty_document(self):
        self.assertEqual(markdown_to_html_node("  \n\n").to_html(), "<div></div>")


if __name__ == "__main__":
    unittest.main()
