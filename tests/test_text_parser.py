from pathlib import Path
from tempfile import TemporaryDirectory

from src.models import FileType
from src.parsers import TextParser


def test_text_parser() -> None:
    with TemporaryDirectory() as temporary_directory:
        test_file = Path(temporary_directory) / "sample.sql"
        test_file.write_text(
            "SELECT * FROM Customers;",
            encoding="utf-8",
        )

        parser = TextParser()
        document = parser.extract_document(test_file)

        assert parser.can_parse(test_file)
        assert document.file_type is FileType.SQL
        assert document.filename == "sample.sql"
        assert document.extension == ".sql"
        assert document.content == "SELECT * FROM Customers;"
        assert document.metadata["encoding"] in {"utf-8-sig", "utf-8"}

        print("TextParser test passed!")
        print(f"Filename: {document.filename}")
        print(f"File type: {document.file_type.value}")
        print(f"Encoding: {document.metadata['encoding']}")
        print(f"Content: {document.content}")


if __name__ == "__main__":
    test_text_parser()