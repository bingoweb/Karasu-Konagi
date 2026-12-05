"""Tests for the PDF download and verification path of k3-references.py (no network, no pymupdf)."""
import hashlib
import http.client
import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent / "k3-references.py"


def load_script():
    """Load the hyphen-named script with a stub pymupdf so the test needs no PDF library."""
    with mock.patch.dict(sys.modules, {"pymupdf": types.ModuleType("pymupdf")}):
        spec = importlib.util.spec_from_file_location("k3_references_under_test", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


class FakeResponse:
    def __init__(self, body=b"", content_type="application/pdf", error=None):
        self.body = body
        self.error = error
        self.headers = {"Content-Type": content_type}

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def read(self):
        if self.error is not None:
            raise self.error
        return self.body


class SourcePdfTest(unittest.TestCase):
    URL = "https://example.invalid/kitap.pdf"
    PDF = b"%PDF-1.7 genuine bytes"

    def setUp(self):
        self.module = load_script()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        patcher = mock.patch.object(self.module, "BASE", base)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.folder = base / "yayinlar"
        self.path = self.folder / "kitap.pdf"
        self.source = {
            "file": "kitap.pdf",
            "url": self.URL,
            "sha256": hashlib.sha256(self.PDF).hexdigest().upper(),
        }

    def leftovers(self):
        return sorted(self.folder.iterdir()) if self.folder.exists() else []

    def download(self, response):
        with mock.patch.object(self.module, "urlopen", return_value=response):
            return self.module.source_pdf(self.source, download=True)

    def test_hash_mismatch_after_download_names_url_type_and_path(self):
        html = b"<html>challenge</html>"
        with self.assertRaises(ValueError) as caught:
            self.download(FakeResponse(html, "text/html; charset=utf-8"))
        message = str(caught.exception)
        self.assertIn(self.URL, message)
        self.assertIn("text/html; charset=utf-8", message)
        self.assertIn(str(self.path), message)
        self.assertEqual(self.leftovers(), [])

    def test_incomplete_read_gives_local_path_hint(self):
        error = http.client.IncompleteRead(b"%PDF", 100)
        with self.assertRaises(ValueError) as caught:
            self.download(FakeResponse(error=error))
        message = str(caught.exception)
        self.assertIn(self.URL, message)
        self.assertIn(str(self.path), message)
        self.assertEqual(self.leftovers(), [])

    def test_os_error_gives_local_path_hint(self):
        with (
            mock.patch.object(self.module, "urlopen", side_effect=OSError("offline")),
            self.assertRaises(ValueError) as caught,
        ):
            self.module.source_pdf(self.source, download=True)
        self.assertIn(str(self.path), str(caught.exception))

    def test_correct_download_is_written_atomically(self):
        with mock.patch.object(Path, "replace", autospec=True, side_effect=Path.replace) as replace:
            data = self.download(FakeResponse(self.PDF))
        self.assertEqual(data, self.PDF)
        self.assertEqual(self.path.read_bytes(), self.PDF)
        self.assertEqual(self.leftovers(), [self.path])
        replace.assert_called_once_with(self.path.with_name("kitap.pdf.part"), self.path)

    def test_existing_file_with_uppercase_hash_is_accepted_without_network(self):
        self.folder.mkdir(parents=True)
        self.path.write_bytes(self.PDF)
        with mock.patch.object(self.module, "urlopen", side_effect=AssertionError("no network")):
            self.assertEqual(self.module.source_pdf(self.source, download=True), self.PDF)

    def test_existing_file_with_wrong_hash_keeps_local_message(self):
        self.folder.mkdir(parents=True)
        self.path.write_bytes(b"other")
        with self.assertRaises(ValueError) as caught:
            self.module.source_pdf(self.source, download=False)
        self.assertIn("SHA-256 mismatch", str(caught.exception))
        self.assertEqual(self.path.read_bytes(), b"other")

    def test_open_reference_hash_is_case_insensitive(self):
        data = b"open reference"
        local = Path("acik") / "foto.jpg"
        (self.module.BASE / local).parent.mkdir(parents=True)
        (self.module.BASE / local).write_bytes(data)
        ref = {"local": local.as_posix(), "url": "https://example.invalid/foto", "sha256": hashlib.sha256(data).hexdigest().upper()}
        self.assertEqual(self.module.open_reference(ref), data)


if __name__ == "__main__":
    unittest.main()
