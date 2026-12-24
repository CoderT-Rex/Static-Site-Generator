import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from main import copy_static, generate_page, generate_pages_recursive


class TestCopyStatic(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "static"
        self.output = Path(temp.name) / "docs"
        self.source.mkdir()

    def test_copies_nested_files_and_empty_directories(self):
        nested = self.source / "images" / "icons"
        nested.mkdir(parents=True)
        (nested / "icon.png").write_bytes(b"\x00\xff")
        (self.source / "empty").mkdir()
        (self.source / "index.css").write_text("body {}")

        copy_static(self.source, self.output)

        self.assertEqual((self.output / "images/icons/icon.png").read_bytes(), b"\x00\xff")
        self.assertTrue((self.output / "empty").is_dir())
        self.assertEqual((self.output / "index.css").read_text(), "body {}")

    def test_rebuild_removes_stale_files_and_directories(self):
        stylesheet = self.source / "index.css"
        stylesheet.write_text("old")
        copy_static(self.source, self.output)
        (self.output / "old").mkdir()
        (self.output / "old/page.html").touch()
        (self.output / "index.html").touch()
        stylesheet.write_text("new")

        copy_static(self.source, self.output)

        self.assertEqual(list(self.output.iterdir()), [self.output / "index.css"])
        self.assertEqual((self.output / "index.css").read_text(), "new")

    def test_invalid_source_keeps_previous_build(self):
        self.output.mkdir()
        previous = self.output / "index.html"
        previous.touch()
        with self.assertRaises(FileNotFoundError):
            copy_static(self.source / "missing", self.output)
        self.assertTrue(previous.exists())

    def test_rejects_overlapping_directories_before_cleanup(self):
        asset = self.source / "index.css"
        asset.touch()
        for output in (self.source, self.source.parent, self.source / "output"):
            with self.subTest(output=output):
                with self.assertRaises(ValueError):
                    copy_static(self.source, output)
                self.assertTrue(asset.exists())


class TestGeneratePage(unittest.TestCase):
    def test_renders_template_in_nested_directory(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "index.md"
            template = root / "template.html"
            destination = root / "docs/blog/index.html"
            source.write_text("# Café\n\nA **short** post.", encoding="utf-8")
            template.write_text(
                "<title>{{ Title }}</title><article>{{ Content }}</article>",
                encoding="utf-8",
            )

            generate_page(source, template, destination)

            self.assertEqual(
                destination.read_text(encoding="utf-8"),
                "<title>Café</title><article><div><h1>Café</h1>"
                "<p>A <b>short</b> post.</p></div></article>",
            )


class TestGeneratePagesRecursive(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.content = root / "content"
        self.content.mkdir()
        self.output = root / "docs"
        self.template = root / "template.html"
        self.template.write_text("<title>{{ Title }}</title>{{ Content }}", encoding="utf-8")

    def test_preserves_paths_and_uses_same_template_for_each_page(self):
        pages = {
            "index.md": "Home",
            "blog/post/index.md": "Post",
            "blog/post/part.two.md": "Part two",
            "contact/index.md": "Contact",
        }
        for path, title in pages.items():
            source = self.content / path
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(f"# {title}", encoding="utf-8")

        generate_pages_recursive(self.content, self.template, self.output)

        for path, title in pages.items():
            with self.subTest(path=path):
                page = (self.output / path).with_suffix(".html")
                self.assertEqual(
                    page.read_text(encoding="utf-8"),
                    f"<title>{title}</title><div><h1>{title}</h1></div>",
                )

    def test_ignores_non_markdown_files_and_preserves_static_assets(self):
        self.output.mkdir()
        stylesheet = self.output / "index.css"
        stylesheet.write_text("body {}", encoding="utf-8")
        (self.content / "notes.txt").write_text("No title", encoding="utf-8")
        (self.content / "post.md").write_text("# Post", encoding="utf-8")

        generate_pages_recursive(self.content, self.template, self.output)

        self.assertEqual(
            {path.name for path in self.output.iterdir()}, {"index.css", "post.html"}
        )
        self.assertEqual(stylesheet.read_text(encoding="utf-8"), "body {}")

    def test_nested_page_uses_basepath_for_local_urls_only(self):
        source = self.content / "blog/post/index.md"
        source.parent.mkdir(parents=True)
        source.write_text(
            "# Post\n\n[Home](/) [Contact](/contact) ![Fox](/images/fox.png) "
            "[Source](https://example.com/) [Next](next.html)",
            encoding="utf-8",
        )
        self.template.write_text(
            '<link href="/index.css" rel="stylesheet">{{ Content }}', encoding="utf-8"
        )

        for basepath in ("/", "/project/"):
            with self.subTest(basepath=basepath):
                generate_pages_recursive(
                    self.content, self.template, self.output, basepath
                )
                page = (self.output / "blog/post/index.html").read_text(encoding="utf-8")
                self.assertIn(f'href="{basepath}index.css"', page)
                self.assertIn(f'href="{basepath}"', page)
                self.assertIn(f'href="{basepath}contact"', page)
                self.assertIn(f'src="{basepath}images/fox.png"', page)
                self.assertIn('href="https://example.com/"', page)
                self.assertIn('href="next.html"', page)


if __name__ == "__main__":
    unittest.main()
