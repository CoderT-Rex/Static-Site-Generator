import unittest

from htmlnode import HTMLNode, LeafNode, ParentNode


class TestHTMLNode(unittest.TestCase):
    def test_default_fields(self):
        node = HTMLNode()
        self.assertIsNone(node.tag)
        self.assertIsNone(node.value)
        self.assertIsNone(node.children)
        self.assertIsNone(node.props)

    def test_missing_props(self):
        node = HTMLNode("p", "Hello")
        self.assertEqual(node.props_to_html(), "")

    def test_empty_props(self):
        node = HTMLNode("p", "Hello", props={})
        self.assertEqual(node.props_to_html(), "")

    def test_single_attribute(self):
        node = HTMLNode("p", "Hello", props={"class": "intro"})
        self.assertEqual(node.props_to_html(), ' class="intro"')

    def test_multiple_attributes(self):
        node = HTMLNode(
            "a",
            "Google",
            props={"href": "https://www.google.com", "target": "_blank"},
        )
        self.assertEqual(
            node.props_to_html(), ' href="https://www.google.com" target="_blank"'
        )

    def test_to_html_requires_subclass(self):
        with self.assertRaises(NotImplementedError):
            HTMLNode().to_html()

    def test_repr_includes_children(self):
        child = HTMLNode("strong", "Hello")
        node = HTMLNode("p", children=[child], props={"class": "intro"})
        self.assertEqual(
            repr(node),
            "HTMLNode(tag='p', value=None, "
            "children=[HTMLNode(tag='strong', value='Hello', children=None, props=None)], "
            "props={'class': 'intro'})",
        )


class TestLeafNode(unittest.TestCase):
    def test_leaf_to_html_p(self):
        node = LeafNode("p", "Hello, world!")
        self.assertEqual(node.to_html(), "<p>Hello, world!</p>")

    def test_leaf_to_html_no_value(self):
        node = LeafNode("p", None)
        with self.assertRaises(ValueError):
            node.to_html()

    def test_raw_text(self):
        node = LeafNode(None, "Rock & roll")
        self.assertEqual(node.to_html(), "Rock & roll")

    def test_empty_string_is_a_value(self):
        node = LeafNode("span", "")
        self.assertEqual(node.to_html(), "<span></span>")

    def test_image_has_no_closing_tag(self):
        node = LeafNode("img", "", {"src": "/fox.png", "alt": "Fox"})
        self.assertEqual(node.to_html(), '<img src="/fox.png" alt="Fox">')

    def test_link_with_attributes(self):
        node = LeafNode("a", "Click me!", {"href": "https://www.google.com"})
        self.assertEqual(
            node.to_html(), '<a href="https://www.google.com">Click me!</a>'
        )

    def test_bold_text(self):
        node = LeafNode("b", "Important")
        self.assertEqual(node.to_html(), "<b>Important</b>")

    def test_rejects_children(self):
        with self.assertRaises(TypeError):
            LeafNode("p", "Hello", children=[])

    def test_repr_omits_children(self):
        node = LeafNode("p", "Hello", {"class": "intro"})
        self.assertEqual(
            repr(node), "LeafNode(tag='p', value='Hello', props={'class': 'intro'})"
        )


class TestParentNode(unittest.TestCase):
    def test_to_html_with_children(self):
        child = LeafNode("span", "child")
        parent = ParentNode("div", [child])
        self.assertEqual(parent.to_html(), "<div><span>child</span></div>")

    def test_to_html_with_grandchildren(self):
        grandchild = LeafNode("b", "grandchild")
        child = ParentNode("span", [grandchild])
        parent = ParentNode("div", [child])
        self.assertEqual(
            parent.to_html(), "<div><span><b>grandchild</b></span></div>"
        )

    def test_mixed_children_preserve_order(self):
        node = ParentNode(
            "p",
            [
                LeafNode("b", "Bold text"),
                LeafNode(None, "Normal text"),
                LeafNode("i", "italic text"),
                LeafNode(None, "Normal text"),
            ],
        )
        self.assertEqual(
            node.to_html(),
            "<p><b>Bold text</b>Normal text<i>italic text</i>Normal text</p>",
        )

    def test_nested_attributes_and_raw_text(self):
        link = ParentNode("a", [LeafNode("b", "docs")], {"href": "/docs"})
        paragraph = ParentNode(
            "p",
            [LeafNode(None, "Read the "), link, LeafNode(None, ".")],
            {"id": "intro"},
        )
        self.assertEqual(
            paragraph.to_html(),
            '<p id="intro">Read the <a href="/docs"><b>docs</b></a>.</p>',
        )

    def test_missing_tag(self):
        for tag in (None, ""):
            with self.subTest(tag=tag):
                node = ParentNode(tag, [LeafNode(None, "Hello")])
                with self.assertRaisesRegex(ValueError, "tag"):
                    node.to_html()

    def test_missing_or_empty_children(self):
        for children in (None, []):
            with self.subTest(children=children):
                node = ParentNode("p", children)
                with self.assertRaisesRegex(ValueError, "child"):
                    node.to_html()

    def test_invalid_child_raises_error(self):
        node = ParentNode("p", [LeafNode("b", None)])
        with self.assertRaisesRegex(ValueError, "value"):
            node.to_html()

    def test_rejects_value_argument(self):
        with self.assertRaises(TypeError):
            ParentNode("p", [LeafNode(None, "Hello")], value="extra")


if __name__ == "__main__":
    unittest.main()
