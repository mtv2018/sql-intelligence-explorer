from __future__ import annotations

from pathlib import Path

import extract_msg

from src.models import FileType, SearchDocument
from src.parsers.base_parser import BaseParser


class MsgParser(BaseParser):
    """Parser for Microsoft Outlook .msg email files."""

    @property
    def supported_extensions(self) -> tuple[str, ...]:
        """Return the extensions supported by this parser."""
        return (".msg",)

    def extract_document(self, file_path: Path) -> SearchDocument:
        """
        Extract searchable content and metadata from an Outlook .msg file.

        Raises:
            FileNotFoundError: If the file does not exist.
            IsADirectoryError: If the path is not a file.
            RuntimeError: If the .msg file cannot be read.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if not file_path.is_file():
            raise IsADirectoryError(
                f"Expected a file, but received: {file_path}"
            )

        try:
            with extract_msg.openMsg(str(file_path)) as message:
                subject = self._clean_value(message.subject)
                sender = self._clean_value(message.sender)
                recipients = self._clean_value(message.to)
                sent_date = self._clean_value(message.date)
                body = self._clean_value(message.body)

        except Exception as error:
            raise RuntimeError(
                f"Unable to read Outlook message: {file_path}"
            ) from error

        searchable_content = self._build_searchable_content(
            subject=subject,
            sender=sender,
            recipients=recipients,
            sent_date=sent_date,
            body=body,
        )

        return SearchDocument(
            file_path=file_path,
            file_type=FileType.EMAIL,
            title=subject or file_path.name,
            content=searchable_content,
            metadata={
                "subject": subject,
                "from": sender,
                "to": recipients,
                "date": sent_date,
            },
        )

    @staticmethod
    def _clean_value(value: object | None) -> str:
        """Convert a possibly missing email value into clean text."""
        if value is None:
            return ""

        return str(value).strip()

    @staticmethod
    def _build_searchable_content(
        subject: str,
        sender: str,
        recipients: str,
        sent_date: str,
        body: str,
    ) -> str:
        """Combine all searchable email fields into one text value."""
        sections = [
            f"Subject: {subject}",
            f"From: {sender}",
            f"To: {recipients}",
            f"Date: {sent_date}",
            "",
            body,
        ]

        return "\n".join(sections).strip()