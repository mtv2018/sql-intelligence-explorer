from pathlib import Path

from src.parsers import MsgParser, ParserRegistry, TextParser
from src.search import FolderSearcher


def test_folder_searcher() -> None:
    sample_folder = Path("tests/sample_data")

    assert sample_folder.exists(), (
        "The folder tests/sample_data does not exist."
    )

    registry = ParserRegistry()
    registry.register(TextParser())
    registry.register(MsgParser())

    searcher = FolderSearcher(registry)

    search_text = input(
        "Enter a word or phrase that appears in your sample email: "
    ).strip()

    results = searcher.search(
        folder_path=sample_folder,
        search_text=search_text,
        match_all=False,
    )

    print()
    print("=" * 70)
    print("FOLDER SEARCH RESULTS")
    print("=" * 70)
    print(f"Search text : {search_text}")
    print(f"Matches     : {len(results)}")

    for document in results:
        print()
        print(f"File       : {document.filename}")
        print(f"Type       : {document.file_type.value}")
        print(f"Title      : {document.title}")
        print(f"Path       : {document.file_path}")

        if document.metadata:
            print("Metadata:")
            for key, value in document.metadata.items():
                print(f"  {key:<10}: {value}")

        print("Preview:")
        print(document.content[:300])
        print("-" * 70)

    if searcher.errors:
        print()
        print("Files that could not be processed:")
        for error in searcher.errors:
            print(f"- {error}")

    assert len(results) > 0, (
        f"No documents contained the search text: {search_text}"
    )

    print()
    print("FolderSearcher test passed!")


if __name__ == "__main__":
    test_folder_searcher()