import io
import json
from pathlib import Path
from text_splitter import split_text
from document_service import store_document
from query_service import retrieve_context
from fastapi import Depends, FastAPI, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq
import os
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
import pymupdf
from PIL import Image
import pytesseract
from langchain_text_splitters import RecursiveCharacterTextSplitter

from auth import hash_password, verify_password, create_access_token
from config import GROQ_API_KEY, TESSERACT_CMD
from database import Base, engine, get_db
from models import User, ChatMessage
from schemas import UserCreate, UserLogin

Base.metadata.create_all(bind=engine)

app = FastAPI()

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="frontend-assets",
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None



def safe_print(label: str, value: str) -> None:
    try:
        print(label, value)
    except UnicodeEncodeError:
        print(label, value.encode("ascii", errors="replace").decode("ascii"))


def default_analysis_result(explanation: str = "") -> dict:
    return {
        "report_type": "medical_record",
        "parameters": [],
        "conditions": {
            "active": [],
            "past": [],
        },
        "procedures": [],
        "issues": [],
        "explanation": explanation,
        "diet": [],
        "exercise": [],
    }

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    extracted_pages = []

    for page in doc:
        text = page.get_text().strip()
        if text:
            extracted_pages.append(text)
            continue

        # Fall back to OCR for scanned/image-only pages.
        pix = page.get_pixmap(dpi=300)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        ocr_text = pytesseract.image_to_string(image).strip()
        extracted_pages.append(ocr_text)
    

    return "\n\n".join(page for page in extracted_pages if page)




def extract_text_from_image(image_bytes: bytes) -> str:
    image = Image.open(io.BytesIO(image_bytes))
    return pytesseract.image_to_string(image).strip()

def get_llm_response(prompt: str) -> str:
    if not groq_client:
        return "Error: Missing GROQ_API_KEY in .env"

    try:
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": "Return only valid JSON.",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""

    except Exception as e:
        return f"Error: {str(e)}"

def parse_llm_json(text: str) -> tuple[dict | None, str | None]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed, None
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and start < end:
        try:
            parsed = json.loads(cleaned[start:end + 1])
            if isinstance(parsed, dict):
                return parsed, None
        except json.JSONDecodeError:
            pass

    return None, "Model response was not valid JSON."

def build_prompt(text: str) -> str:
    return f"""
You are a doctor who does medical report analysis.

REPORT:
{text}

IMPORTANT:
You MUST return ONLY valid JSON. No explanation text outside JSON.

STEP 1: Identify report type:
- LAB REPORT → numerical test values
- MEDICAL RECORD → conditions, visits, procedures

STEP 2:

IF MEDICAL RECORD:
- Extract strictly from sections like:
  - "Recent Health Observations"
  - "Encounters"
  - "Procedures"

- Identify:
  1. ACTIVE conditions → only those marked ACTIVE
  2. PAST conditions → marked RESOLVED or old
  3. Procedures → surgeries only

⚠️ CRITICAL RULES:
- If a condition is marked "Active" → MUST go in active list
- If marked "Resolved" → MUST go in past list
- Do NOT mix procedures with conditions
- Do NOT ignore "Recent Health Observations"

STEP 3:
- issues = ONLY active conditions

STEP 4:
- Give short explanation
- Give general diet & exercise

POST-PROCESSING RULES (VERY IMPORTANT):

- CONDITIONS:
  - Keep ONLY real diseases or diagnoses
  - REMOVE entries that are:
    - procedures (e.g., surgery, cesarean)
    - events (e.g., labor & delivery)
    - recovery states (e.g., convalescence, recovery)
  
- PROCEDURES:
  - Remove duplicates with same meaning
    Example:
      "Cholecystectomy" = "Gall bladder surgery"
      → keep only ONE

- OUTPUT CLEANING:
  - Each condition must be a clear medical diagnosis and also give the name that can be understand by a patient (e.g., "Type 2 Diabetes" instead of just "Diabetes") like deficiency of vitamin D, hypertension, etc.
  - Each procedure must be a distinct surgery

OUTPUT STRICT JSON ONLY:

{{
  "report_type": "medical_record or lab_report",
  "conditions": {{
    "active": [],
    "past": []
  }},
  "procedures": [],
  "issues": [],
  "explanation": "",
  "diet": [],
  "exercise": []
}}
"""
@app.get("/api")
def api_root():
    return {"message": "API is running"}

@app.get("/")
def root():
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "API is running", "frontend": "Build frontend/dist first to serve UI"}

@app.post("/api/signup")
@app.post("/signup")
def signup(user: UserCreate, db: Session = Depends(get_db)):

    try:
        existing_user = db.query(User).filter(User.email == user.email).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="User already exists")

        hashed_pw = hash_password(user.password)

        new_user = User(
            email=user.email,
            hashed_password=hashed_pw
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return {"message": "User created successfully"}
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database error during signup: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Signup failed: {e}")


# LOGIN
@app.post("/api/login")
@app.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):

    try:
        db_user = db.query(User).filter(User.email == user.email).first()

        if not db_user:
            raise HTTPException(status_code=400, detail="Invalid credentials")

        if not verify_password(user.password, db_user.hashed_password):
            raise HTTPException(status_code=400, detail="Invalid credentials")

        token = create_access_token({"user_id": db_user.id})

        return {"access_token": token, "token_type": "bearer"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Login failed: {e}")

@app.post("/api/analyse")
@app.post("/analyse")
async def analyse(file: UploadFile = File(...)):

    try:
        contents = await file.read()

        # Extract text
        if file.content_type == "application/pdf":
            extracted_text = extract_text_from_pdf(contents)
        elif file.content_type in ["image/png", "image/jpeg", "image/jpg"]:
            extracted_text = extract_text_from_image(contents)
        else:
            return {"error": "Unsupported file type"}

        if not extracted_text.strip():
            return {"error": "No text extracted"}

        # Clean text
        extracted_text = " ".join(extracted_text.split())
        extracted_text = extracted_text.replace("\n", " ").replace("\r", " ")

        safe_print("TEXT:", extracted_text)

        # Build prompt
        prompt = build_prompt(extracted_text)

        # Call the model
        answer = get_llm_response(prompt)

        safe_print("RAW LLM:", answer)  # debug

        if answer.startswith("Error:"):
            return {"error": answer}

        parsed, parse_error = parse_llm_json(answer)
        if parse_error:
            fallback = default_analysis_result(
                "The report was processed, but the AI response could not be parsed into structured JSON."
            )
            return {
                "error": parse_error,
                "raw_result": answer,
                "result": fallback,
            }

        # RAG: Store in Pinecone
        chunks = split_text(extracted_text)
        doc_id = store_document(chunks)

        if not doc_id:
            return {"error": "Failed to store document embeddings. Please check your API configuration and try again."}

        return {"result": parsed, "doc_id": doc_id}
    except Exception as e:
        return {"error": f"Analysis failed: {e}"}
    

@app.post("/api/chat")
@app.post("/chat")
def chat(query: str, doc_id: str = None, db: Session = Depends(get_db)):
    try:
        user_id = "temp"  # replace with JWT later

        # 1. get context
        context = retrieve_context(query, doc_id=doc_id)

        if not context:
            return {"answer": "No relevant information found in report"}

        # 2. prompt
        prompt = f"""
You are a medical assistant helping a patient understand their medical report. Use ONLY the provided context to answer the question.
give answers if question is about diet plans or any other specific topic the thing you can answer and he ask for remedies for specific conditions
if disease is curable give answers otherwise tell to cosnult a doctor.
please explain the disease or paramaeters in simple terms if patient asks .

CONTEXT:
{context}

QUESTION:
{query}
"""

        # 3. LLM response
        answer = get_llm_response(prompt)

        # 4. SAVE TO DATABASE
        if doc_id:
            db.add(ChatMessage(
                user_id=user_id,
                doc_id=doc_id,
                role="user",
                message=query
            ))

            db.add(ChatMessage(
                user_id=user_id,
                doc_id=doc_id,
                role="assistant",
                message=answer
            ))
            db.commit()

        # 5. return response
        return {"answer": answer}
    except Exception as e:
        return {"error": str(e)}

@app.get("/chat/history")
def get_chat_history(doc_id: str, db: Session = Depends(get_db)):

    user_id = "temp"  # later replace with JWT

    messages = db.query(ChatMessage).filter(
        ChatMessage.user_id == user_id,
        ChatMessage.doc_id == doc_id
    ).order_by(ChatMessage.id.asc()).all()

    return {
        "doc_id": doc_id,
        "messages": [
            {
                "role": msg.role,
                "message": msg.message
            }
            for msg in messages
        ]
    }

@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "API is running", "frontend": "Build frontend/dist first to serve UI"}
