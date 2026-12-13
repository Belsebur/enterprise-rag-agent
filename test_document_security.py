import io
import zipfile
from unittest.mock import patch, MagicMock
import app.services.document_service as document_service
from app.services.document_service import validate_document_content
from tempfile import NamedTemporaryFile


def run_test(name, content, extension, should_pass):
    try:
        validate_document_content(content, extension)

        if should_pass:
            print(f"PASS: {name}")
        else:
            print(f"FAIL: {name} - Invalid file was accepted")

    except ValueError:
        if should_pass:
            print(f"FAIL: {name} - Valid file was rejected")
        else:
            print(f"PASS: {name}")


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
            archive.writestr(
                f"extra/file_{index}.txt",
                "test"
            )

    return buffer.getvalue()

def test_pdf_reader_limits():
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

            expected_limits = {
                "root_object_recovery_limit": 10_000,
                "xref_stream_maximum_entries": 200_000,
                "xref_rebuild_maximum_entries": 200_000
            }

            first_call = mock_reader.call_args.kwargs
            assert first_call == expected_limits

            mock_reader.reset_mock()

            mock_reader.return_value.pages = []

            document_service.get_document_metadata(file_path)

            second_call = mock_reader.call_args.kwargs
            assert second_call == expected_limits

    print("PASS: PDF extraction reader limits")
    print("PASS: PDF metadata reader limits")

if __name__ == "__main__":

    print("\n========== PDF TESTS ==========")

    run_test(
        "Valid PDF signature",
        b"%PDF-1.7\nTest document",
        ".pdf",
        True
    )

    run_test(
        "Invalid PDF content",
        b"This is not a PDF",
        ".pdf",
        False
    )

    test_pdf_reader_limits()
    print("\n========== DOCX TESTS ==========")

    run_test(
        "Valid DOCX structure",
        create_valid_docx(),
        ".docx",
        True
    )

    run_test(
        "Invalid DOCX content",
        b"Not a DOCX file",
        ".docx",
        False
    )

    run_test(
        "DOCX missing required files",
        b"PK\x03\x04invalid",
        ".docx",
        False
    )

    original_limit = document_service.MAX_DOCX_UNCOMPRESSED_SIZE

    try:
        document_service.MAX_DOCX_UNCOMPRESSED_SIZE = 512

        run_test(
            "DOCX exceeding uncompressed size limit",
            create_oversized_docx(),
            ".docx",
            False
        )

    finally:
        document_service.MAX_DOCX_UNCOMPRESSED_SIZE = original_limit

    original_entries_limit = document_service.MAX_DOCX_ENTRIES

    try:
        document_service.MAX_DOCX_ENTRIES = 1000

        run_test(
            "DOCX exceeding entry count limit",
            create_docx_with_too_many_entries(),
            ".docx",
            False
        )

    finally:
        document_service.MAX_DOCX_ENTRIES = original_entries_limit

    print("\n========== TXT TESTS ==========")

    run_test(
        "Valid UTF-8 TXT",
        "Enterprise RAG Agent".encode("utf-8"),
        ".txt",
        True
    )

    run_test(
        "Invalid UTF-8 TXT",
        b"\xff\xfe\xfa",
        ".txt",
        False
    )

    run_test(
        "TXT containing null bytes",
        b"Invalid\x00content",
        ".txt",
        False
    )

    print("\n========== EXTENSION TESTS ==========")

    run_test(
        "Unsupported extension",
        b"Some content",
        ".exe",
        False
    )
