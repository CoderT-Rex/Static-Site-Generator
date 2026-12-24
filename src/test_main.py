import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from main import copy_static, generate_page


class TestCopyStatic(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "static"
        self.output = Path(temp.name) / "public"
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
            destination = root / "public/blog/index.html"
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


if __name__ == "__main__":
    unittest.main()
