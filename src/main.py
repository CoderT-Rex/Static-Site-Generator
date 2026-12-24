import logging
import shutil
from pathlib import Path

from markdown_blocks import extract_title, markdown_to_html_node


def copy_static(source: str | Path, destination: str | Path) -> None:
    """Clear the output directory and copy the full static directory into it."""
    source = Path(source).resolve()
    destination = Path(destination)
    if not source.is_dir():
        raise FileNotFoundError(f"Missing static directory: {source}")
    if destination.is_symlink():
        raise ValueError("The output directory cannot be a symbolic link")
    destination = destination.resolve()
    if source.is_relative_to(destination) or destination.is_relative_to(source):
        raise ValueError("Source and destination directories must not overlap")

    if destination.exists():
        for entry in destination.iterdir():
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()

    _copy_directory(source, destination)


def _copy_directory(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for entry in source.iterdir():
        target = destination / entry.name
        if entry.is_dir() and not entry.is_symlink():
            _copy_directory(entry, target)
        else:
            shutil.copy2(entry, target, follow_symlinks=False)
            logging.info("Copied %s -> %s", entry, target)


def generate_page(
    from_path: str | Path, template_path: str | Path, dest_path: str | Path
) -> None:
    print(f"Generating page from {from_path} to {dest_path} using {template_path}")
    markdown = Path(from_path).read_text(encoding="utf-8")
    template = Path(template_path).read_text(encoding="utf-8")
    title = extract_title(markdown)
    content = markdown_to_html_node(markdown).to_html()
    page = template.replace("{{ Title }}", title).replace("{{ Content }}", content)

    destination = Path(dest_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")


def generate_pages_recursive(
    dir_path_content: str | Path, template_path: str | Path, dest_dir_path: str | Path
) -> None:
    """Render Markdown files while preserving their paths under the output directory."""
    destination = Path(dest_dir_path)
    for entry in Path(dir_path_content).iterdir():
        if entry.is_symlink():
            continue
        target = destination / entry.name
        if entry.is_dir():
            generate_pages_recursive(entry, template_path, target)
        elif entry.is_file() and entry.suffix.lower() in {".md", ".markdown"}:
            generate_page(entry, template_path, target.with_suffix(".html"))


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    root = Path(__file__).resolve().parent.parent
    copy_static(root / "static", root / "public")
    generate_pages_recursive(root / "content", root / "template.html", root / "public")


if __name__ == "__main__":
    main()
