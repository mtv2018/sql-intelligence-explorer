from pathlib import Path

from src.models import FileType
from src.parsers import MsgParser


def test_msg_parser() -> None:
    sample_folder = Path("tests/sample_data")

    msg_files = list(sample_folder.glob("*.msg"))

    assert len(msg_files) > 0, (
        "No sample .msg file found in tests/sample_data"
    )

    parser = MsgParser()

    document = parser.extract_document(msg_files[0])

    # Verify the parser produced the correct document
    assert document.file_type is FileType.EMAIL

    assert document.filename.endswith(".msg")

    assert len(document.content) > 0

    print()
    print("=" * 70)
    print("MSG PARSER TEST PASSED")
    print("=" * 70)

    print(f"Filename : {document.filename}")
    print(f"Title    : {document.title}")
    print(f"Type     : {document.file_type.value}")

    print()

    print("Metadata")

    for key, value in document.metadata.items():
        print(f"  {key:<10}: {value}")

    print()

    print("Body Preview")
    print("-" * 70)
    print(document.content[:800])
    print("-" * 70)


if __name__ == "__main__":
    test_msg_parser()