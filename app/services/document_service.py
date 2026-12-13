import hashlib
import io
import re
import unicodedata
import zipfile
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk

MAX_DOCX_UNCOMPRESSED_SIZE = 50 * 1024 * 1024
MAX_DOCX_ENTRIES = 1000
PDF_ROOT_OBJECT_RECOVERY_LIMIT = 10_000
PDF_XREF_MAXIMUM_ENTRIES = 200_000
PDF_XREF_REBUILD_MAXIMUM_ENTRIES = 200_000

def validate_document_content(
    content: bytes,
    extension: str
) -> None:

    if extension == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file")

    elif extension == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = set(archive.namelist())
                if len(archive.infolist()) > MAX_DOCX_ENTRIES:
                    raise ValueError("DOCX contains too many entries")

                required_files = {
                    "[Content_Types].xml",
                    "word/document.xml"
                }

                if not required_files.issubset(names):
                    raise ValueError("Invalid DOCX file")

                MAX_UNCOMPRESSED_SIZE = MAX_DOCX_UNCOMPRESSED_SIZE
                total_uncompressed_size = sum(
                    info.file_size
                    for info in archive.infolist()
                )

                if total_uncompressed_size > MAX_UNCOMPRESSED_SIZE:
                    raise ValueError("DOCX expanded size exceeds limit")

                if any(info.file_size > MAX_UNCOMPRESSED_SIZE for info in archive.infolist()):
                    raise ValueError("DOCX contains an oversized file")

        except zipfile.BadZipFile:
            raise ValueError("Invalid DOCX file")


    elif extension == ".txt":
        if b"\x00" in content:
            raise ValueError("Invalid TXT file")

        try:
            content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("TXT file must use UTF-8 encoding")

    else:
        raise ValueError("Unsupported file format")


def extract_document_pages(file_path: str) -> list[tuple[str, int | None]]:
    path = Path(file_path)
    extension = path.suffix.lower()

    pages = []

    if extension == ".pdf":
        reader = PdfReader(
            file_path,
            root_object_recovery_limit=PDF_ROOT_OBJECT_RECOVERY_LIMIT,
            xref_stream_maximum_entries=PDF_XREF_MAXIMUM_ENTRIES,
            xref_rebuild_maximum_entries=PDF_XREF_REBUILD_MAXIMUM_ENTRIES
        )

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()

            if page_text:
                pages.append((page_text, page_number))

    elif extension == ".docx":
        document = DocxDocument(file_path)

        text = "\n\n".join(
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ).strip()

        if text:
            pages.append((text, None))

    elif extension == ".txt":
        text = path.read_text(encoding="utf-8").strip()

        if text:
            pages.append((text, None))

    else:
        raise ValueError("Unsupported file format")

    if not pages:
        raise ValueError("Document contains no extractable text")

    return pages


def extract_text(file_path: str) -> str:
    pages = extract_document_pages(file_path)

    return "\n\n".join(
        page_text for page_text, _ in pages
    )


def get_document_metadata(file_path: str) -> dict:
    path = Path(file_path)
    extension = path.suffix.lower()

    file_size = path.stat().st_size
    page_count = None

    if extension == ".pdf":
        reader = PdfReader(
            file_path,
            root_object_recovery_limit=PDF_ROOT_OBJECT_RECOVERY_LIMIT,
            xref_stream_maximum_entries=PDF_XREF_MAXIMUM_ENTRIES,
            xref_rebuild_maximum_entries=PDF_XREF_REBUILD_MAXIMUM_ENTRIES
        )
        page_count = len(reader.pages)

    return {
        "file_size": file_size,
        "page_count": page_count
    }


def split_into_chunks(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150
) -> list[str]:

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk configuration")

    paragraphs = re.split(r"\n\s*\n", text.strip())

    words = []
    paragraph_ends = set()
    sentence_ends = set()

    for paragraph in paragraphs:
        paragraph_words = paragraph.split()

        if not paragraph_words:
            continue

        for word in paragraph_words:
            words.append(word)

            if re.search(r'[.!?]["\')\]]?$', word):
                sentence_ends.add(len(words))

        paragraph_ends.add(len(words))

    if not words:
        return []

    chunks = []
    start = 0
    total_words = len(words)

    while start < total_words:
        max_end = min(start + chunk_size, total_words)
        end = max_end

        if max_end < total_words:
            min_preferred_end = start + int(chunk_size * 0.5)

            paragraph_candidates = [
                position for position in paragraph_ends
                if min_preferred_end <= position <= max_end
            ]

            sentence_candidates = [
                position for position in sentence_ends
                if min_preferred_end <= position <= max_end
            ]

            if paragraph_candidates:
                end = max(paragraph_candidates)

            elif sentence_candidates:
                end = max(sentence_candidates)

        chunk_words = words[start:end]
        chunks.append(" ".join(chunk_words))

        if end >= total_words:
            break

        start = end - overlap

    return chunks


def split_pages_into_chunks(
    pages: list[tuple[str, int | None]],
    chunk_size: int = 1000,
    overlap: int = 150
) -> list[tuple[str, int | None]]:

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk configuration")

    chunks = []

    for page_text, page_number in pages:
        if not page_text or not page_text.strip():
            continue

        page_chunks = split_into_chunks(
            text=page_text,
            chunk_size=chunk_size,
            overlap=overlap
        )

        for chunk in page_chunks:
            chunks.append((chunk, page_number))

    return chunks



def calculate_content_hash(text: str) -> str:
    normalized_text = " ".join(text.split())

    return hashlib.sha256(
        normalized_text.encode("utf-8")
    ).hexdigest()


def save_document(
    db: Session,
    filename: str,
    content_type: str,
    chunks: list[tuple[str, int | None]],
    content_hash: str,
    file_size: int,
    page_count: int | None = None
) -> Document:

    document = Document(
        filename=filename,
        content_type=content_type,
        content_hash=content_hash,
        file_size=file_size,
        page_count=page_count
    )

    db.add(document)
    db.flush()

    for index, (chunk_text, page_number) in enumerate(chunks):
        db_chunk = DocumentChunk(
            document_id=document.id,
            content=chunk_text,
            chunk_index=index,
            page_number=page_number
        )

        db.add(db_chunk)

    db.commit()
    db.refresh(document)

    return document

def normalize_heading(text: str) -> str:
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    return text
