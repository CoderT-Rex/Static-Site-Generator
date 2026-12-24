import unittest

from htmlnode import LeafNode
from textnode import TextNode, TextType, text_node_to_html_node


class TestTextNode(unittest.TestCase):
    def test_eq(self):
        node = TextNode("This is a text node", TextType.BOLD)
        other = TextNode("This is a text node", TextType.BOLD)
        self.assertEqual(node, other)

    def test_url_defaults_to_none(self):
        node = TextNode("Hello", TextType.TEXT)
        self.assertIsNone(node.url)
        self.assertEqual(node, TextNode("Hello", TextType.TEXT, None))

    def test_equal_links(self):
        node = TextNode("Boot.dev", TextType.LINK, "https://www.boot.dev")
        other = TextNode("Boot.dev", TextType.LINK, "https://www.boot.dev")
        self.assertEqual(node, other)

    def test_different_text(self):
        node = TextNode("Hello", TextType.BOLD)
        other = TextNode("Goodbye", TextType.BOLD)
        self.assertNotEqual(node, other)

    def test_different_text_type(self):
        node = TextNode("Hello", TextType.BOLD)
        other = TextNode("Hello", TextType.ITALIC)
        self.assertNotEqual(node, other)

    def test_different_urls(self):
        node = TextNode("Docs", TextType.LINK, "https://example.com/docs")
        other = TextNode("Docs", TextType.LINK, "https://example.org/docs")
        self.assertNotEqual(node, other)


class TestTextNodeToHTMLNode(unittest.TestCase):
    def test_text(self):
        node = TextNode("This is a text node", TextType.TEXT)
        leaf = text_node_to_html_node(node)
        self.assertIsInstance(leaf, LeafNode)
        self.assertIsNone(leaf.tag)
        self.assertEqual(leaf.value, "This is a text node")
        self.assertIsNone(leaf.props)

    def test_bold(self):
        node = TextNode("Important", TextType.BOLD)
        self.assertEqual(text_node_to_html_node(node).to_html(), "<b>Important</b>")

    def test_italic(self):
        node = TextNode("Emphasis", TextType.ITALIC)
        self.assertEqual(text_node_to_html_node(node).to_html(), "<i>Emphasis</i>")

    def test_code(self):
        node = TextNode("print(42)", TextType.CODE)
        self.assertEqual(text_node_to_html_node(node).to_html(), "<code>print(42)</code>")

    def test_link(self):
        node = TextNode("Boot.dev", TextType.LINK, "https://www.boot.dev")
        leaf = text_node_to_html_node(node)
        self.assertEqual(leaf.to_html(), '<a href="https://www.boot.dev">Boot.dev</a>')

    def test_image(self):
        node = TextNode("A red fox", TextType.IMAGE, "/fox.png")
        leaf = text_node_to_html_node(node)
        self.assertIsInstance(leaf, LeafNode)
        self.assertEqual(leaf.tag, "img")
        self.assertEqual(leaf.value, "")
        self.assertEqual(leaf.props, {"src": "/fox.png", "alt": "A red fox"})

    def test_unknown_text_type(self):
        node = TextNode("Unknown", "unsupported")
        with self.assertRaises(ValueError):
            text_node_to_html_node(node)


if __name__ == "__main__":
    unittest.main()
