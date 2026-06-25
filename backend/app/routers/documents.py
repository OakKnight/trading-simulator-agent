"""Document Upload & Vectorization Router for US 5.3.

POST   /api/documents/upload — Upload a document (multipart/form-data)
GET    /api/documents         — List current user's documents
DELETE /api/documents/{id}    — Delete a document + chunks + Qdrant vectors
"""

import logging
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User, UserDocument, DocumentStatus
from app.schemas import DocumentResponse, UploadResponse
from app.services import DocumentService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])

# ── Constants ──

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".csv"}
MAX_FILE_SIZE = 10 * 1024 * 1024       # 10 MB
MAX_USER_STORAGE = 100 * 1024 * 1024   # 100 MB

# Ensure upload directory exists
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ── Helpers ──

def _validate_file_extension(filename: str) -> str:
    """Validate file extension and return the normalized extension."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    return ext


# ── Endpoints ──

@router.post("/upload", status_code=201, response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a document for AI-assisted analysis.

    Accepted formats: PDF, TXT, MD, CSV.
    Max file size: 10 MB.
    Max total storage per user: 100 MB.

    The file is saved to disk with a UUID name (masked).
    Text extraction and vectorization happen asynchronously via BackgroundTasks.
    """
    # 1. Validate file extension
    ext = _validate_file_extension(file.filename or "unknown")

    # 2. Validate file size
    contents = await file.read()
    file_size = len(contents)
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large ({file_size / 1024 / 1024:.1f} MB). Maximum is {MAX_FILE_SIZE / 1024 / 1024:.0f} MB.",
        )

    # 3. Check user storage quota
    service = DocumentService(db)
    used = service.get_user_storage_used(current_user.user_id)
    if used + file_size > MAX_USER_STORAGE:
        raise HTTPException(
            status_code=400,
            detail=f"Storage quota exceeded ({used / 1024 / 1024:.1f} MB + {file_size / 1024 / 1024:.1f} MB > {MAX_USER_STORAGE / 1024 / 1024:.0f} MB).",
        )

    # 4. Save to disk with UUID masking
    unique_name = f"{uuid4()}{ext}"
    file_path = UPLOAD_DIR / unique_name
    file_path.write_bytes(contents)

    # 5. Create DB record
    file_type = ext.lstrip(".")
    doc = UserDocument(
        user_id=current_user.user_id,
        filename=file.filename or unique_name,
        file_type=file_type,
        file_size=file_size,
        file_path=str(file_path.resolve()),
        status=DocumentStatus.processing,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 6. Schedule background processing (creates its own DB session)
    background_tasks.add_task(DocumentService.process_document, document_id=doc.document_id)

    logger.info("Document %d uploaded: %s (%s, %d bytes)", doc.document_id, doc.filename, file_type, file_size)
    return UploadResponse(document_id=doc.document_id)


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all documents uploaded by the current user, newest first."""
    service = DocumentService(db)
    return service.get_user_documents(current_user.user_id)


@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a document, its chunk records, and Qdrant vectors.

    Only the owner can delete their own documents.
    """
    service = DocumentService(db)
    try:
        await service.delete_document(document_id, current_user.user_id)
        return {"message": "Document deleted"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
