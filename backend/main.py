from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from backend.config import BASE_DIR, GEMINI_MODEL
from backend import brain, memory, documents, tasks

app = FastAPI(title="Personal AI Assistant", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/files/outputs", StaticFiles(directory=str(documents.OUTPUTS_DIR)), name="outputs")


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    session_id: str


@app.get("/")
def serve_ui():
    return FileResponse(BASE_DIR / "frontend" / "index.html")


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "model": GEMINI_MODEL,
    }


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    try:
        mem_ctx = memory.build_memory_context(req.message)
        memory.save_message(req.session_id, "user", req.message)
        reply = brain.chat(req.message, session_id=req.session_id, memory_context=mem_ctx)
        memory.save_message(req.session_id, "model", reply)
        return ChatResponse(reply=reply, session_id=req.session_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/chat/upload", response_model=ChatResponse)
async def chat_upload_endpoint(
    file: UploadFile = File(...),
    message: str = Form("Analyze this file"),
    session_id: str = Form("default"),
):
    dest = documents.UPLOADS_DIR / file.filename
    dest.write_bytes(await file.read())
    try:
        mem_ctx = memory.build_memory_context(message)
        memory.save_message(session_id, "user", f"[Uploaded {file.filename}] {message}")
        reply = brain.chat(message, session_id=session_id, memory_context=mem_ctx, file_path=dest)
        memory.save_message(session_id, "model", reply)
        return ChatResponse(reply=reply, session_id=session_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/sessions")
def get_sessions():
    return memory.list_sessions()


@app.get("/sessions/{session_id}/messages")
def get_session_messages(session_id: str):
    return memory.get_session_messages(session_id)


class RenameSessionRequest(BaseModel):
    title: str


@app.patch("/sessions/{session_id}")
def rename_session(session_id: str, req: RenameSessionRequest):
    if not req.title.strip():
        raise HTTPException(status_code=400, detail="Title cannot be empty")
    memory.rename_session(session_id, req.title.strip())
    return {"status": "renamed", "id": session_id, "title": req.title.strip()}


class PinSessionRequest(BaseModel):
    pinned: bool


@app.patch("/sessions/{session_id}/pin")
def pin_session(session_id: str, req: PinSessionRequest):
    memory.pin_session(session_id, req.pinned)
    return {"status": "updated", "id": session_id, "pinned": req.pinned}


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    memory.delete_session(session_id)
    brain.clear_history(session_id)
    return {"status": "deleted", "id": session_id}


@app.get("/tasks")
def get_tasks(status: str = "", category: str = ""):
    return tasks.list_tasks(status=status, category=category)


@app.post("/tasks")
def create_task(title: str, category: str = "todo", due_at: str = "", notes: str = ""):
    return tasks.add_task(title, category, due_at, notes)


@app.patch("/tasks/{task_id}/complete")
def mark_task_done(task_id: int):
    return {"completed": tasks.complete_task(task_id)}


@app.delete("/tasks/{task_id}")
def remove_task(task_id: int):
    return {"deleted": tasks.delete_task(task_id)}


@app.get("/memory/preferences")
def list_preferences():
    return memory.get_preferences()


@app.post("/memory/preferences")
def save_preference(key: str, value: str):
    memory.set_preference(key, value)
    return {"status": "saved", "key": key, "value": value}


@app.get("/memory/projects")
def list_projects():
    return memory.get_projects()


@app.post("/memory/projects")
def save_project(name: str, description: str = "", status: str = "active"):
    memory.upsert_project(name, description, status)
    return {"status": "saved", "name": name}
