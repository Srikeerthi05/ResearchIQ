import os
from typing import Literal
from pathlib import Path
from uuid import uuid4

from threading import Lock
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from fastapi import Request

from backend.app.llm import LLMBusy
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.rag import answer_question
from backend.app.paper_search import build_search_index


# Create FastAPI application
app = FastAPI(
    title="ResearchIQ API",
    description="AI-powered Multi-Document Research Assistant",
    version="2.0.0"
)


# Allow frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://research-iq-rho.vercel.app"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEMO_MODE = os.getenv("RESEARCHIQ_DEMO_MODE", "false").lower() == "true"

DATA_ROOT = PROJECT_ROOT / "data"

if DEMO_MODE:
    DATA_ROOT = DATA_ROOT / "demo"

UPLOAD_DIR = DATA_ROOT / "uploads"

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
DEMO_DOCUMENTS = {
    "attn_tables_v3": "Attention Is All You Need",
    "b232242abe6a4d69bfa808fb284b04c1": "BERT"
}

# Global demo request limit
limiter = Limiter(
    key_func=lambda request: "researchiq-demo",
    enabled=DEMO_MODE
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

# Allow only one active inference request
inference_lock = Lock()

# Request structure for asking questions
class QuestionRequest(BaseModel):

    document_id: str = Field(
        min_length=1,
        description="ID of the uploaded research paper"
    )

    question: str = Field(
        min_length=3,
        max_length=1000,
        description="Question about the research paper"
    )

    retrieval_method: Literal["dense", "hybrid"] = Field(
        default="hybrid",
        description="Retrieval method to use"
    )


# Root endpoint
@app.get("/")
def home():

    return {
        "message": "Welcome to ResearchIQ API!",
        "status": "Running"
    }


# Upload research paper
@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if DEMO_MODE:
        raise HTTPException(
            status_code=403,
            detail="Public demo uses preloaded research papers."
        )
    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    # Read uploaded file
    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded PDF is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="PDF exceeds the 20 MB upload limit."
        )

    # Check PDF signature
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    # Generate unique document ID
    document_id = uuid4().hex

    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    pdf_path = UPLOAD_DIR / f"{document_id}.pdf"

    try:

        # Save uploaded PDF
        pdf_path.write_bytes(content)

        # Build and save its FAISS index
        index, chunks = build_search_index(
            pdf_path,
            document_id
        )

        return {
            "message": "PDF uploaded and indexed successfully!",
            "document_id": document_id,
            "filename": file.filename,
            "total_chunks": len(chunks),
            "status": "Ready for questions"
        }

    except ValueError as e:

        pdf_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:

        pdf_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail=f"PDF processing failed: {str(e)}"
        )


# Ask questions about a selected paper
@app.post("/ask")
@limiter.limit("5/minute")
def ask_question(request: Request, payload: QuestionRequest):

    if DEMO_MODE and payload.document_id not in DEMO_DOCUMENTS:
        raise HTTPException(
            status_code=404,
            detail="Document not available in public demo."
        )

    acquired = False

    if DEMO_MODE:
        acquired = inference_lock.acquire(blocking=False)

        if not acquired:
            raise HTTPException(
                status_code=503,
                detail="ResearchIQ is busy. Please try again shortly."
            )

    try:

        result = answer_question(
            payload.question,
            payload.document_id,
            retrieval_method=payload.retrieval_method
        )

        return {
            "document_id": payload.document_id,
            "question": payload.question,
            "answer": result["answer"],
            "sources": result["sources"],
            "retrieval_method": result["retrieval_method"],
            "numeric_evidence": result.get("numeric_evidence", []),
            "context": result["context"],
            "numeric_resolution": result.get("numeric_resolution"),
            "numeric_validation": result.get("numeric_validation"),
        }

    except FileNotFoundError:

        raise HTTPException(
            status_code=404,
            detail="Document index not found."
        )
    except LLMBusy:
        raise HTTPException(
            status_code=503,
            detail="The demo is currently busy. Please try again shortly."
    )
    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
               "ResearchIQ processing failed."
                if DEMO_MODE
                else str(e)
            )
        )

    finally:

        if acquired:
            inference_lock.release()
            
@app.get("/demo/documents")
def get_demo_documents():

    if not DEMO_MODE:
        raise HTTPException(
            status_code=404,
            detail="Demo mode is disabled."
        )

    return [
        {
            "document_id": document_id,
            "filename": title + ".pdf"
        }
        for document_id, title in DEMO_DOCUMENTS.items()
    ]