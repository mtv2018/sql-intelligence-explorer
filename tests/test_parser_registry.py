from pathlib import Path

from src.parsers import ParserRegistry, TextParser


def test_parser_registry() -> None:
    registry = ParserRegistry()

    text_parser = TextParser()

    registry.register(text_parser)

    sql_file = Path("sample.sql")
    txt_file = Path("notes.txt")
    msg_file = Path("email.msg")

    assert registry.get_parser(sql_file) is text_parser
    assert registry.get_parser(txt_file) is text_parser
    assert registry.get_parser(msg_file) is None

    assert registry.can_parse(sql_file)
    assert registry.can_parse(txt_file)
    assert not registry.can_parse(msg_file)

    print("ParserRegistry test passed!")
    print(f"Registered parsers : {len(registry)}")
    print(f"Supported extensions: {registry.supported_extensions}")


if __name__ == "__main__":
    test_parser_registry()