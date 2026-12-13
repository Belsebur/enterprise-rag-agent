
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends

from app.core.database import SessionLocal
from app.models.document import Document, DocumentChunk
from sqlalchemy import func
from app.core.security import verify_api_key

from app.services.document_service import (
    extract_document_pages,
    split_pages_into_chunks,
    save_document,
    calculate_content_hash,
    get_document_metadata,
    validate_document_content
)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
    dependencies=[Depends(verify_api_key)]
)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format"
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty file"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File too large"
        )

    try:
        validate_document_content(content, extension)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


    db = SessionLocal()

    try:
        with NamedTemporaryFile(
            suffix=extension,
            delete=False
        ) as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name

        try:
            pages = extract_document_pages(temp_path)

            text = "\n\n".join(
                page_text for page_text, _ in pages
            )

            content_hash = calculate_content_hash(text)
            metadata = get_document_metadata(temp_path)

            existing_document = (
                db.query(Document)
                .filter(Document.content_hash == content_hash)
                .first()
            )

            if existing_document:
                return {
                    "message": "Document already exists",
                    "document_id": existing_document.id,
                    "filename": existing_document.filename,
                    "chunks_created": 0,
                    "duplicate": True
                }

        finally:
            Path(temp_path).unlink(missing_ok=True)

        chunks = split_pages_into_chunks(pages)

        document = save_document(
            db=db,
            filename=Path(file.filename or "document").name,
            content_type=file.content_type or "application/octet-stream",
            chunks=chunks,
            content_hash=content_hash,
            file_size=metadata["file_size"],
            page_count=metadata["page_count"]
        )

        return {
            "message": "Document uploaded successfully",
            "document_id": document.id,
            "filename": document.filename,
            "chunks_created": len(chunks),
            "file_size": document.file_size,
            "page_count": document.page_count,
            "duplicate": False
        }

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        logging.exception("Error while processing document")
        raise HTTPException(
            status_code=500,
            detail="Document processing failed"
        )

    finally:
        db.close()

@router.get("/")
def list_documents():
    db = SessionLocal()

    try:
        documents = (
            db.query(
                Document.id,
                Document.filename,
                Document.content_type,
                Document.file_size,
                Document.page_count,
                Document.created_at,
                func.count(DocumentChunk.id).label("chunk_count"),
                func.count(DocumentChunk.embedding).label("indexed_chunks")
            )
            .outerjoin(
                DocumentChunk,
                Document.id == DocumentChunk.document_id
            )
            .group_by(Document.id)
            .order_by(Document.created_at.desc())
            .all()
        )

        return {
            "total_documents": len(documents),
            "documents": [
                {
                    "id": doc.id,
                    "filename": doc.filename,
                    "content_type": doc.content_type,
                    "file_size": doc.file_size,
                    "page_count": doc.page_count,
                    "created_at": doc.created_at.isoformat() if doc.created_at else None,
                    "chunk_count": doc.chunk_count,
                    "indexed_chunks": doc.indexed_chunks,
                    "indexing_status": (
                        "indexed"
                        if doc.chunk_count > 0 and doc.indexed_chunks == doc.chunk_count
                        else "pending"
                    )
                }
                for doc in documents
            ]
        }

    except Exception:
        db.rollback()
        logging.exception("Error while listing documents")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve documents"
        )

    finally:
        db.close()
