import re

from textnode import TextNode, TextType

_LABEL_AND_URL = r"\[([^\[\]]*)\]\(([^()]*)\)"
_IMAGE_PATTERN = re.compile("!" + _LABEL_AND_URL)
# Exclude opening brackets immediately preceded by an image marker.
_LINK_PATTERN = re.compile(r"(?<!!)" + _LABEL_AND_URL)


def text_to_textnodes(text: str) -> list[TextNode]:
    nodes = [TextNode(text, TextType.TEXT)]
    # Parse code and URLs first so their contents stay literal.
    nodes = split_nodes_delimiter(nodes, "`", TextType.CODE)
    nodes = split_nodes_image(nodes)
    nodes = split_nodes_link(nodes)
    nodes = split_nodes_delimiter(nodes, "**", TextType.BOLD)
    return split_nodes_delimiter(nodes, "_", TextType.ITALIC)


def extract_markdown_images(text: str) -> list[tuple[str, str]]:
    return _IMAGE_PATTERN.findall(text)


def extract_markdown_links(text: str) -> list[tuple[str, str]]:
    return _LINK_PATTERN.findall(text)


def split_nodes_image(old_nodes: list[TextNode]) -> list[TextNode]:
    return _split_nodes_by_pattern(old_nodes, _IMAGE_PATTERN, TextType.IMAGE)


def split_nodes_link(old_nodes: list[TextNode]) -> list[TextNode]:
    return _split_nodes_by_pattern(old_nodes, _LINK_PATTERN, TextType.LINK)


def _split_nodes_by_pattern(
    old_nodes: list[TextNode], pattern: re.Pattern[str], text_type: TextType
) -> list[TextNode]:
    new_nodes = []
    for node in old_nodes:
        if node.text_type != TextType.TEXT:
            new_nodes.append(node)
            continue

        start = 0
        for match in pattern.finditer(node.text):
            preceding_text = node.text[start : match.start()]
            if preceding_text:
                new_nodes.append(TextNode(preceding_text, TextType.TEXT))
            label, url = match.groups()
            new_nodes.append(TextNode(label, text_type, url))
            start = match.end()

        if start == 0:
            new_nodes.append(node)
        elif start < len(node.text):
            new_nodes.append(TextNode(node.text[start:], TextType.TEXT))

    return new_nodes


def split_nodes_delimiter(
    old_nodes: list[TextNode], delimiter: str, text_type: TextType
) -> list[TextNode]:
    new_nodes = []
    for node in old_nodes:
        if node.text_type != TextType.TEXT:
            new_nodes.append(node)
            continue

        parts = node.text.split(delimiter)
        if len(parts) % 2 == 0:
            raise ValueError(f"Missing closing delimiter {delimiter!r} in {node.text!r}")

        for index, part in enumerate(parts):
            if not part:
                continue
            # Even positions are plain text, odd positions are inside a pair.
            part_type = TextType.TEXT if index % 2 == 0 else text_type
            new_nodes.append(TextNode(part, part_type))

    return new_nodes
