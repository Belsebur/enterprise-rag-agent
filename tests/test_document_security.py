import io
import zipfile
from tempfile import NamedTemporaryFile
from unittest.mock import patch

import pytest

import app.services.document_service as document_service
from app.services.document_service import validate_document_content


def create_valid_docx():
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")

    return buffer.getvalue()


def create_oversized_docx():
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "A" * 1024)

    return buffer.getvalue()


def create_docx_with_too_many_entries():
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")

        for index in range(999):
            archive.writestr(f"extra/file_{index}.txt", "test")

    return buffer.getvalue()


@pytest.mark.parametrize(
    ("content", "extension", "should_pass"),
    [
        (b"%PDF-1.7\nTest document", ".pdf", True),
        (b"This is not a PDF", ".pdf", False),
        (create_valid_docx(), ".docx", True),
        (b"Not a DOCX file", ".docx", False),
        (b"PK\x03\x04invalid", ".docx", False),
        (
            "Enterprise RAG Agent".encode("utf-8"),
            ".txt",
            True
        ),
        (b"\xff\xfe\xfa", ".txt", False),
        (b"Invalid\x00content", ".txt", False),
        (b"Some content", ".exe", False),
    ],
    ids=[
        "valid-pdf",
        "invalid-pdf",
        "valid-docx",
        "invalid-docx",
        "docx-missing-required-files",
        "valid-utf8-txt",
        "invalid-utf8-txt",
        "txt-with-null-bytes",
        "unsupported-extension",
    ]
)
def test_document_content_validation(content, extension, should_pass):
    if should_pass:
        validate_document_content(content, extension)
    else:
        with pytest.raises(ValueError):
            validate_document_content(content, extension)


def test_docx_uncompressed_size_limit(monkeypatch):
    monkeypatch.setattr(
        document_service,
        "MAX_DOCX_UNCOMPRESSED_SIZE",
        512
    )

    with pytest.raises(ValueError):
        validate_document_content(
            create_oversized_docx(),
            ".docx"
        )


def test_docx_entry_count_limit(monkeypatch):
    monkeypatch.setattr(
        document_service,
        "MAX_DOCX_ENTRIES",
        1000
    )

    with pytest.raises(ValueError):
        validate_document_content(
            create_docx_with_too_many_entries(),
            ".docx"
        )


def test_pdf_reader_limits():
    expected_limits = {
        "root_object_recovery_limit": 10_000,
        "xref_stream_maximum_entries": 200_000,
        "xref_rebuild_maximum_entries": 200_000
    }

    with NamedTemporaryFile(suffix=".pdf") as temp_file:
        file_path = temp_file.name

        with patch(
            "app.services.document_service.PdfReader"
        ) as mock_reader:

            mock_reader.return_value.pages = []

            try:
                document_service.extract_document_pages(file_path)
            except ValueError:
                pass

            assert mock_reader.call_args.kwargs == expected_limits

            mock_reader.reset_mock()
            mock_reader.return_value.pages = []

            document_service.get_document_metadata(file_path)

            assert mock_reader.call_args.kwargs == expected_limits
