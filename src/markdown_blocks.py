import re
from enum import Enum

from htmlnode import HTMLNode, LeafNode, ParentNode
from inline_markdown import text_to_textnodes
from textnode import TextNode, TextType, text_node_to_html_node


class BlockType(Enum):
    PARAGRAPH = "paragraph"
    HEADING = "heading"
    CODE = "code"
    QUOTE = "quote"
    UNORDERED_LIST = "unordered_list"
    ORDERED_LIST = "ordered_list"


def extract_title(markdown: str) -> str:
    in_code = False
    for line in markdown.splitlines():
        line = line.strip()
        if line == "```":
            in_code = not in_code
        elif not in_code and line.startswith("# "):
            return line[2:].strip()
    raise ValueError("Markdown document is missing an h1 heading")


def markdown_to_blocks(markdown: str) -> list[str]:
    blocks = []
    lines = []
    in_code = False
    for line in markdown.splitlines():
        if not in_code and not line.strip():
            if lines:
                blocks.append("\n".join(lines).strip())
                lines = []
            continue

        if line == "```" and (not lines or in_code):
            in_code = not in_code
        lines.append(line)

    if lines:
        blocks.append("\n".join(lines).strip())
    return blocks


def block_to_block_type(block: str) -> BlockType:
    if re.match(r"#{1,6} +\S", block):
        return BlockType.HEADING

    lines = block.split("\n")
    if len(lines) >= 2 and lines[0] == lines[-1] == "```":
        return BlockType.CODE
    if all(line.startswith(">") for line in lines):
        return BlockType.QUOTE
    if all(line.startswith("- ") for line in lines):
        return BlockType.UNORDERED_LIST
    if all(line.startswith(f"{i}. ") for i, line in enumerate(lines, start=1)):
        return BlockType.ORDERED_LIST
    return BlockType.PARAGRAPH


def markdown_to_html_node(markdown: str) -> ParentNode:
    children = [block_to_html_node(block) for block in markdown_to_blocks(markdown)]
    # An empty document still needs a renderable root.
    return ParentNode("div", children or [LeafNode(None, "")])


def text_to_children(text: str) -> list[HTMLNode]:
    children = [text_node_to_html_node(node) for node in text_to_textnodes(text)]
    return children or [LeafNode(None, "")]


def block_to_html_node(block: str) -> ParentNode:
    match block_to_block_type(block):
        case BlockType.PARAGRAPH:
            return ParentNode("p", text_to_children(block.replace("\n", " ")))
        case BlockType.HEADING:
            marker, text = block.split(" ", 1)
            return ParentNode(f"h{len(marker)}", text_to_children(text.lstrip()))
        case BlockType.CODE:
            code = block.removeprefix("```\n").removesuffix("```")
            child = text_node_to_html_node(TextNode(code, TextType.CODE))
            return ParentNode("pre", [child])
        case BlockType.QUOTE:
            text = " ".join(line[1:].strip() for line in block.split("\n"))
            return ParentNode("blockquote", text_to_children(text))
        case BlockType.UNORDERED_LIST:
            return _list_to_html_node(block, "ul")
        case BlockType.ORDERED_LIST:
            return _list_to_html_node(block, "ol")


def _list_to_html_node(block: str, tag: str) -> ParentNode:
    items = []
    for line in block.split("\n"):
        _, text = line.split(" ", 1)
        items.append(ParentNode("li", text_to_children(text.lstrip())))
    return ParentNode(tag, items)
