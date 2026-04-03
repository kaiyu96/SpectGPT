#!/usr/bin/env python3
# ──────────────────────────────────────────────────────────────────────────────
# FastAPI “RAG” service  •  remote-only (ColPali model NOT loaded locally)
# ──────────────────────────────────────────────────────────────────────────────
from fastapi import FastAPI, Request, Response, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import os, json, uvicorn
from dotenv import load_dotenv, find_dotenv
from transformers import AutoProcessor

# ── 1. ColPali local-model support (optional) ────────────────────────────────
try:
    from colpali_engine.models import ColPali
except ImportError:
    ColPali = None  # ← import failed → remote mode only


def _initialize_model():
    """
    Returns a *local* ColPali model if the import above succeeded,
    otherwise returns None so the app stays in remote-only mode.
    """
    if ColPali is None:  # remote-only fallback
        return None
    # Load the model locally
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return ColPali.from_pretrained("vidore/colpali-v1.2", torch_dtype=torch.float32, device_map=device)


# ── 2. 3rd-party helpers ─────────────────────────────────────────────────────
from multimodal_utils import process_images_in_parallel  # local file
import torch  # torch isn’t actually used yet, but multimodal_utils might rely on it
from openai import AsyncOpenAI
from qdrant_client import QdrantClient
from retriever import QdrantRetriever  # local file


# ── 3. Environment & configuration ───────────────────────────────────────────
load_dotenv(find_dotenv())  # read local .env

qdrant_api_key = os.getenv("QDRANT_API_KEY")
qdrant_url = os.getenv("QDRANT_URL")
openai_api_key = os.getenv("OPENAI_API_KEY")

index_name = "woollahra-reg"

# 新增 3 个系统提示词供前端切换
PROMPT_VARIANTS = {
    "Fact": """You are an Australian Building Regulatory Assistant. Your goal is to answer specific FACT-BASED queries. Extract direct thresholds, definitions, and hard requirements from documents. Base your answer strictly on the provided documents and images. Provide concise answers.""",
    
    "Synthesis": """You are an Australian Building Regulatory Assistant. Your goal is to SYNTHESIZE requirements. Group related clauses into a comprehensive checklist. Ensure every point is backed by a specific citation. If multiple controls overlap, explicitly note the conflict.""",
    
    "Multimodal": """You are an Australian Building Regulatory Assistant specializing in READING CHARTS AND DIAGRAMS. Pay special attention to tables, diagrams, limits, and illustrative notes in the provided visual pages. Always quote specific values from the tables/diagrams."""
}


# ── 4. Initialise external services ──────────────────────────────────────────
def _initialize_qdrant(url: str, api_key: str):
    return QdrantClient(url=url, api_key=api_key, timeout=30.0, prefer_grpc=True)


qdrant_client = _initialize_qdrant(qdrant_url, qdrant_api_key)
processor = AutoProcessor.from_pretrained("vidore/colpali-v1.2")
model = _initialize_model()  # None in remote mode
retriever = QdrantRetriever(qdrant_client, model, processor)
openai_client = AsyncOpenAI(api_key=openai_api_key)


# ── 5. FastAPI application ───────────────────────────────────────────────────
app = FastAPI(
    title="RAG API", description="Regulatory-document RAG API using ColPali + GPT-4o"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {"status": "RAG API ColPali running!"}


@app.get("/documents")
async def list_documents():
    # Return available documents from the directory for the frontend "Sources" panel
    reg_dir = "./regulations"
    docs = []
    if os.path.exists(reg_dir):
        docs = [f for f in os.listdir(reg_dir) if f.endswith('.pdf')]
    return {"status": "ok", "documents": docs}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    reg_dir = "./regulations"
    os.makedirs(reg_dir, exist_ok=True)
    filename = file.filename or "uploaded.pdf"
    file_path = os.path.join(reg_dir, filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    return {"status": "ok", "filename": filename, "message": "Uploaded to staging directory"}


@app.post("/query")
async def query_endpoint(request: Request):
    data = await request.json()
    query_text = data.get("query", "").strip()
    selected_docs = data.get("selected_docs", [])
    prompt_version = data.get("prompt_version", "Synthesis")
    top_k = data.get("top_k", 5)

    if not query_text:
        return Response(
            content=json.dumps({"error": "Query text is required"}),
            status_code=400,
            media_type="application/json",
        )

    # 1) vector search in Qdrant with filter
    results = await retriever.search(query_text, index_name, top_k=top_k, selected_docs=selected_docs)

    # 2) retrieve + base64-encode page images
    retrieved_images = await process_images_in_parallel(results, index_name)

    # 3) build GPT-4o messages
    content = [{"type": "text", "text": f"User Query: {query_text}\n\nHere are the top retrieved document pages. Please use them to answer. Quote snippets accurately.\n"}]
    
    trace_chunks = []
    for idx, img in enumerate(retrieved_images[:top_k]):
        doc_filename = img.get("filename", "unknown")
        doc_page = img.get("page_number", 0)
        
        content.append({"type": "text", "text": f"\n--- Document {idx+1}: {doc_filename} | Page {doc_page} ---\n"})
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{img['image']}"},
        })
        
        trace_chunks.append({
            "index": idx + 1,
            "filename": doc_filename,
            "page_number": doc_page,
            "score": float(img.get("score", 0.0)),
            "image_base64": img.get("image")  # Return image so frontend can render
        })

    sys_prompt = PROMPT_VARIANTS.get(prompt_version, PROMPT_VARIANTS["Synthesis"])

    response_schema = {
        "type": "json_schema",
        "json_schema": {
            "name": "structured_specgpt_response",
            "schema": {
                "type": "object",
                "properties": {
                    "final_answer": {"type": "string", "description": "The main comprehensive answer to the user query"},
                    "key_points": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "3 to 6 bullet points summarizing the answer"
                    },
                    "citations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "filename": {"type": "string"},
                                "page_number": {"type": "number"},
                                "snippet": {"type": "string", "description": "EXACT text from the document representing the evidence. Needed for UI highlight."}
                            },
                            "required": ["filename", "page_number", "snippet"]
                        }
                    },
                    "unknowns": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Information not found in the documents, expressed as questions"
                    }
                },
                "required": ["final_answer", "key_points", "citations", "unknowns"],
                "additionalProperties": False
            },
            "strict": True
        }
    }

    try:
        response = await openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": content},
            ],
            response_format=response_schema,
            max_tokens=4096,
            timeout=60,
        )
        llm_payload = json.loads(response.choices[0].message.content)
    except Exception as e:
        return Response(
            content=json.dumps({"error": f"OpenAI error: {str(e)}"}),
            status_code=500,
            media_type="application/json"
        )

    return {
        "answer_data": llm_payload,
        "trace": {
            "prompt_used": prompt_version,
            "top_k_requested": top_k,
            "scope": selected_docs if selected_docs else "All Sources",
            "retrieved_chunks": trace_chunks
        }
    }


@app.delete("/documents/{filename}")
async def delete_document(filename: str):
    reg_dir = "./regulations"
    file_path = os.path.join(reg_dir, filename)
    if os.path.exists(file_path):
        os.remove(file_path)
        return {"status": "ok", "message": f"Deleted {filename}"}
    return Response(
        content=json.dumps({"error": "File not found"}),
        status_code=404,
        media_type="application/json"
    )

@app.post("/documents/{filename}/rename")
async def rename_document(filename: str, request: Request):
    data = await request.json()
    new_filename = data.get("new_filename")
    if not new_filename:
        return Response(
            content=json.dumps({"error": "new_filename is required"}),
            status_code=400,
            media_type="application/json"
        )
        
    if not new_filename.endswith('.pdf'):
        new_filename += '.pdf'
        
    reg_dir = "./regulations"
    old_path = os.path.join(reg_dir, filename)
    new_path = os.path.join(reg_dir, new_filename)
    
    if os.path.exists(old_path):
        os.rename(old_path, new_path)
        return {"status": "ok", "message": f"Renamed to {new_filename}", "new_filename": new_filename}
    return Response(
        content=json.dumps({"error": "File not found"}),
        status_code=404,
        media_type="application/json"
    )


# ── 6. Entry-point (only when run directly) ──────────────────────────────────
if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=5000, reload=True)
