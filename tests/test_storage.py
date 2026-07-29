import tempfile
import unittest
from pathlib import Path

from core.resource_manager import initialize_user_data
from core.snippet_repository import SnippetRepository


class SnippetRepositoryTests(unittest.TestCase):
    def test_lists_supported_files_in_name_order(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            snippets_dir = Path(temp_dir)
            (snippets_dir / "b.py").write_text("b", encoding="utf-8")
            (snippets_dir / "A.c").write_text("a", encoding="utf-8")
            (snippets_dir / "ignored.bin").write_bytes(b"x")

            files = SnippetRepository(snippets_dir).list_files()

            self.assertEqual(
                [path.name for path in files],
                ["A.c", "b.py"],
            )

    def test_generated_files_do_not_overwrite_existing_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repository = SnippetRepository(Path(temp_dir))
            first = repository.save_generated("demo.py", "first")
            second = repository.save_generated("demo.py", "second")

            self.assertNotEqual(first, second)
            self.assertEqual(first.read_text(encoding="utf-8"), "first")
            self.assertEqual(second.read_text(encoding="utf-8"), "second")

    def test_rejects_unsupported_imports(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "sample.bin"
            source.write_bytes(b"data")
            repository = SnippetRepository(root / "snippets")

            with self.assertRaises(ValueError):
                repository.import_file(source)


class ResourceManagerTests(unittest.TestCase):
    def test_fills_missing_resources_without_overwriting_user_files(self):
        with tempfile.TemporaryDirectory() as internal_temp:
            with tempfile.TemporaryDirectory() as user_temp:
                internal_dir = Path(internal_temp)
                user_dir = Path(user_temp)
                source = internal_dir / "data" / "prompt.txt"
                source.parent.mkdir(parents=True)
                source.write_text("default", encoding="utf-8")

                destination = user_dir / "data" / "prompt.txt"
                destination.parent.mkdir(parents=True)
                destination.write_text("custom", encoding="utf-8")

                initialize_user_data(internal_dir, user_dir)

                self.assertEqual(
                    destination.read_text(encoding="utf-8"),
                    "custom",
                )


if __name__ == "__main__":
    unittest.main()
