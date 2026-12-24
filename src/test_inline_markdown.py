import unittest

from inline_markdown import (
    extract_markdown_images,
    extract_markdown_links,
    split_nodes_delimiter,
    split_nodes_image,
    split_nodes_link,
    text_to_textnodes,
)
from textnode import TextNode, TextType


class TestSplitNodesDelimiter(unittest.TestCase):
    def test_inline_code_preserves_spaces(self):
        node = TextNode("This is text with a `code block` word", TextType.TEXT)
        self.assertEqual(
            split_nodes_delimiter([node], "`", TextType.CODE),
            [
                TextNode("This is text with a ", TextType.TEXT),
                TextNode("code block", TextType.CODE),
                TextNode(" word", TextType.TEXT),
            ],
        )

    def test_bold_at_both_ends(self):
        node = TextNode("**first** and **last**", TextType.TEXT)
        self.assertEqual(
            split_nodes_delimiter([node], "**", TextType.BOLD),
            [
                TextNode("first", TextType.BOLD),
                TextNode(" and ", TextType.TEXT),
                TextNode("last", TextType.BOLD),
            ],
        )

    def test_adjacent_italic_spans(self):
        node = TextNode("_one__two_ _three_", TextType.TEXT)
        self.assertEqual(
            split_nodes_delimiter([node], "_", TextType.ITALIC),
            [
                TextNode("one", TextType.ITALIC),
                TextNode("two", TextType.ITALIC),
                TextNode(" ", TextType.TEXT),
                TextNode("three", TextType.ITALIC),
            ],
        )

    def test_successive_passes_leave_formatted_text_intact(self):
        node = TextNode("**bold `literal`** and `code`", TextType.TEXT)
        bold_nodes = split_nodes_delimiter([node], "**", TextType.BOLD)
        result = split_nodes_delimiter(bold_nodes, "`", TextType.CODE)
        self.assertEqual(
            result,
            [
                TextNode("bold `literal`", TextType.BOLD),
                TextNode(" and ", TextType.TEXT),
                TextNode("code", TextType.CODE),
            ],
        )
        self.assertIs(result[0], bold_nodes[0])

    def test_multiple_nodes_preserve_link_and_order(self):
        link = TextNode("my_docs", TextType.LINK, "/docs")
        nodes = [
            TextNode("_Read_ ", TextType.TEXT),
            link,
            TextNode(" _now_", TextType.TEXT),
        ]
        result = split_nodes_delimiter(nodes, "_", TextType.ITALIC)
        self.assertEqual(
            result,
            [
                TextNode("Read", TextType.ITALIC),
                TextNode(" ", TextType.TEXT),
                link,
                TextNode(" ", TextType.TEXT),
                TextNode("now", TextType.ITALIC),
            ],
        )
        self.assertIs(result[2], link)

    def test_no_delimiter_returns_new_list(self):
        nodes = [TextNode("Plain text", TextType.TEXT)]
        result = split_nodes_delimiter(nodes, "**", TextType.BOLD)
        self.assertEqual(result, nodes)
        self.assertIsNot(result, nodes)

    def test_empty_input(self):
        self.assertEqual(split_nodes_delimiter([], "_", TextType.ITALIC), [])

    def test_missing_closing_delimiter(self):
        for delimiter, text_type in (
            ("**", TextType.BOLD),
            ("_", TextType.ITALIC),
            ("`", TextType.CODE),
        ):
            with self.subTest(delimiter=delimiter):
                text = f"{delimiter}ok{delimiter} then {delimiter}unfinished"
                node = TextNode(text, TextType.TEXT)
                with self.assertRaisesRegex(ValueError, "Missing closing delimiter"):
                    split_nodes_delimiter([node], delimiter, text_type)


class TestMarkdownExtraction(unittest.TestCase):
    def test_extract_markdown_images(self):
        text = (
            "This is text with a ![rick roll](https://i.imgur.com/aKaOqIh.gif) "
            "and ![obi wan](https://i.imgur.com/fJRm4Vk.jpeg)"
        )
        self.assertEqual(
            extract_markdown_images(text),
            [
                ("rick roll", "https://i.imgur.com/aKaOqIh.gif"),
                ("obi wan", "https://i.imgur.com/fJRm4Vk.jpeg"),
            ],
        )

    def test_extract_markdown_links(self):
        text = (
            "Read [to boot dev](https://www.boot.dev) "
            "and [to youtube](https://www.youtube.com/@bootdotdev)."
        )
        self.assertEqual(
            extract_markdown_links(text),
            [
                ("to boot dev", "https://www.boot.dev"),
                ("to youtube", "https://www.youtube.com/@bootdotdev"),
            ],
        )

    def test_mixed_images_and_links(self):
        text = "![Logo](/logo.png)[Home](/)![Map](/map.jpg)[Docs](/docs)"
        self.assertEqual(
            extract_markdown_images(text),
            [("Logo", "/logo.png"), ("Map", "/map.jpg")],
        )
        self.assertEqual(
            extract_markdown_links(text), [("Home", "/"), ("Docs", "/docs")]
        )

    def test_empty_alt_text(self):
        matches = extract_markdown_images("![](/icon.svg)")
        self.assertEqual(matches, [("", "/icon.svg")])

    def test_repeated_links_keep_query_and_fragment(self):
        text = "[Search](/find?q=fox&page=2#top)"
        self.assertEqual(
            extract_markdown_links(text + text),
            [("Search", "/find?q=fox&page=2#top")] * 2,
        )

    def test_no_matches(self):
        for text in ("", "Just text", "https://www.boot.dev", "[label] (url)"):
            with self.subTest(text=text):
                self.assertEqual(extract_markdown_images(text), [])
                self.assertEqual(extract_markdown_links(text), [])

    def test_incomplete_markup_does_not_swallow_later_matches(self):
        text = "![broken](oops ![Fox](/fox.png) [open [Home](/)"
        self.assertEqual(extract_markdown_images(text), [("Fox", "/fox.png")])
        self.assertEqual(extract_markdown_links(text), [("Home", "/")])


class TestSplitImagesAndLinks(unittest.TestCase):
    def test_split_images(self):
        node = TextNode(
            "This is text with an ![image](https://i.imgur.com/zjjcJKZ.png) "
            "and another ![second image](https://i.imgur.com/3elNhQu.png)",
            TextType.TEXT,
        )
        self.assertEqual(
            split_nodes_image([node]),
            [
                TextNode("This is text with an ", TextType.TEXT),
                TextNode("image", TextType.IMAGE, "https://i.imgur.com/zjjcJKZ.png"),
                TextNode(" and another ", TextType.TEXT),
                TextNode(
                    "second image", TextType.IMAGE, "https://i.imgur.com/3elNhQu.png"
                ),
            ],
        )

    def test_split_links(self):
        node = TextNode(
            "Visit [Boot.dev](https://www.boot.dev) and "
            "[YouTube](https://www.youtube.com/@bootdotdev).",
            TextType.TEXT,
        )
        self.assertEqual(
            split_nodes_link([node]),
            [
                TextNode("Visit ", TextType.TEXT),
                TextNode("Boot.dev", TextType.LINK, "https://www.boot.dev"),
                TextNode(" and ", TextType.TEXT),
                TextNode(
                    "YouTube", TextType.LINK, "https://www.youtube.com/@bootdotdev"
                ),
                TextNode(".", TextType.TEXT),
            ],
        )

    def test_adjacent_images_with_empty_alt_text(self):
        node = TextNode("![](/icon.svg)![Map](/map.png)", TextType.TEXT)
        self.assertEqual(
            split_nodes_image([node]),
            [
                TextNode("", TextType.IMAGE, "/icon.svg"),
                TextNode("Map", TextType.IMAGE, "/map.png"),
            ],
        )

    def test_adjacent_identical_links(self):
        node = TextNode("[Home](/)[Home](/)", TextType.TEXT)
        self.assertEqual(
            split_nodes_link([node]),
            [
                TextNode("Home", TextType.LINK, "/"),
                TextNode("Home", TextType.LINK, "/"),
            ],
        )

    def test_link_pass_skips_image_with_same_label_and_url(self):
        node = TextNode("![Map](/map.png) [Map](/map.png)", TextType.TEXT)
        self.assertEqual(
            split_nodes_link([node]),
            [
                TextNode("![Map](/map.png) ", TextType.TEXT),
                TextNode("Map", TextType.LINK, "/map.png"),
            ],
        )

    def test_image_pass_leaves_link_and_trailing_text(self):
        node = TextNode("[Home](/) ![Logo](/logo.png) here", TextType.TEXT)
        self.assertEqual(
            split_nodes_image([node]),
            [
                TextNode("[Home](/) ", TextType.TEXT),
                TextNode("Logo", TextType.IMAGE, "/logo.png"),
                TextNode(" here", TextType.TEXT),
            ],
        )

    def test_both_passes_in_either_order(self):
        nodes = [TextNode("[Docs](/docs) ![Fox](/fox.png)[Top](#top)", TextType.TEXT)]
        expected = [
            TextNode("Docs", TextType.LINK, "/docs"),
            TextNode(" ", TextType.TEXT),
            TextNode("Fox", TextType.IMAGE, "/fox.png"),
            TextNode("Top", TextType.LINK, "#top"),
        ]
        self.assertEqual(split_nodes_link(split_nodes_image(nodes)), expected)
        self.assertEqual(split_nodes_image(split_nodes_link(nodes)), expected)

    def test_multiple_nodes_preserve_code(self):
        code = TextNode("![Fox](/fox.png) [Home](/)", TextType.CODE)
        nodes = [
            TextNode("![Logo](/logo.svg)", TextType.TEXT),
            code,
            TextNode("[Search](/find?q=fox#top)", TextType.TEXT),
        ]
        result = split_nodes_link(split_nodes_image(nodes))
        self.assertEqual(
            result,
            [
                TextNode("Logo", TextType.IMAGE, "/logo.svg"),
                code,
                TextNode("Search", TextType.LINK, "/find?q=fox#top"),
            ],
        )
        self.assertIs(result[1], code)

    def test_no_matches_and_incomplete_markup(self):
        nodes = [
            TextNode("Plain text", TextType.TEXT),
            TextNode("![image](incomplete", TextType.TEXT),
            TextNode("[link](incomplete", TextType.TEXT),
        ]
        for split in (split_nodes_image, split_nodes_link):
            with self.subTest(split=split.__name__):
                result = split(nodes)
                self.assertEqual(result, nodes)
                self.assertIsNot(result, nodes)

    def test_empty_input(self):
        self.assertEqual(split_nodes_image([]), [])
        self.assertEqual(split_nodes_link([]), [])


class TestTextToTextNodes(unittest.TestCase):
    def test_all_inline_types(self):
        text = (
            "This is **text** with an _italic_ word and a `code block` "
            "and an ![obi wan image](https://i.imgur.com/fJRm4Vk.jpeg) "
            "and a [link](https://boot.dev)"
        )
        self.assertEqual(
            text_to_textnodes(text),
            [
                TextNode("This is ", TextType.TEXT),
                TextNode("text", TextType.BOLD),
                TextNode(" with an ", TextType.TEXT),
                TextNode("italic", TextType.ITALIC),
                TextNode(" word and a ", TextType.TEXT),
                TextNode("code block", TextType.CODE),
                TextNode(" and an ", TextType.TEXT),
                TextNode(
                    "obi wan image", TextType.IMAGE, "https://i.imgur.com/fJRm4Vk.jpeg"
                ),
                TextNode(" and a ", TextType.TEXT),
                TextNode("link", TextType.LINK, "https://boot.dev"),
            ],
        )

    def test_plain_text_preserves_whitespace(self):
        text = "  Just plain text.  "
        self.assertEqual(text_to_textnodes(text), [TextNode(text, TextType.TEXT)])

    def test_empty_text(self):
        self.assertEqual(text_to_textnodes(""), [])

    def test_adjacent_formats(self):
        self.assertEqual(
            text_to_textnodes("**one**_two_`three`**four**"),
            [
                TextNode("one", TextType.BOLD),
                TextNode("two", TextType.ITALIC),
                TextNode("three", TextType.CODE),
                TextNode("four", TextType.BOLD),
            ],
        )

    def test_code_keeps_markdown_literal(self):
        code = "**bold** _italic_ [link](/docs) ![image](/fox.png)"
        self.assertEqual(
            text_to_textnodes(f"`{code}`"), [TextNode(code, TextType.CODE)]
        )

    def test_underscores_in_urls_are_not_italic(self):
        self.assertEqual(
            text_to_textnodes("[Read](/start_here) ![Fox](/red_fox.png)"),
            [
                TextNode("Read", TextType.LINK, "/start_here"),
                TextNode(" ", TextType.TEXT),
                TextNode("Fox", TextType.IMAGE, "/red_fox.png"),
            ],
        )

    def test_unclosed_delimiter(self):
        with self.assertRaisesRegex(ValueError, "Missing closing delimiter"):
            text_to_textnodes("Some **unfinished text")


if __name__ == "__main__":
    unittest.main()
