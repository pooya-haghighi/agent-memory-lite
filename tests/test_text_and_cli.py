import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from agent_memory_lite import normalize, tokenize
from agent_memory_lite.cli import main


class NormalizeTests(unittest.TestCase):
    def test_lowercase_and_accents(self):
        self.assertEqual(normalize("Café"), "cafe")

    def test_arabic_variants_folded(self):
        self.assertEqual(normalize("يك"), "یک")

    def test_digits_folded(self):
        self.assertEqual(normalize("۱۲۳ ٤٥٦"), "123 456")

    def test_tokenize_splits_punctuation(self):
        self.assertEqual(tokenize("hello, world! foo_bar"), ["hello", "world", "foo", "bar"])

    def test_tokenize_persian(self):
        self.assertEqual(tokenize("سلام دنیا"), ["سلام", "دنیا"])


class CliTests(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.unlink(self.db)

    def tearDown(self):
        if os.path.exists(self.db):
            os.unlink(self.db)

    def run_cli(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--db", self.db, *argv])
        self.assertEqual(code, 0)
        return out.getvalue()

    def test_add_search_list_flow(self):
        self.assertIn("stored memory #1", self.run_cli("add", "User likes tea", "--tag", "pref"))
        self.assertIn("User likes tea", self.run_cli("search", "tea"))
        self.assertIn("User likes tea", self.run_cli("list"))

    def test_search_no_match_message(self):
        self.run_cli("add", "something")
        self.assertIn("no memories matched", self.run_cli("search", "zzz"))

    def test_list_empty_message(self):
        self.assertIn("no memories stored", self.run_cli("list"))


if __name__ == "__main__":
    unittest.main()
