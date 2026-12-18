import mimetypes
import time
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import quote
from google import genai
from google.genai import types
from backend.config import GEMINI_API_KEY, GEMINI_MODEL
from backend import memory, research, documents, tasks, coding

SYSTEM_INSTRUCTION = (
    "You are VECTOR, a capable, concise, and proactive personal AI assistant. "
    "You help the user with conversation, task management, internet research, "
    "document analysis & editing (PDF, Word, Excel, CSV, images), coding, and remembering "
    "their preferences and ongoing projects. "
    "When the user asks for current information, research, or to compare sources, use web_search "
    "and fetch_webpage. When they ask to edit an uploaded Word/Excel file or generate a chart, "
    "When the user asks to edit an uploaded PDF/Word/Excel file or generate a chart, "
    "use the document tools and share the returned download URL. Use plain Unicode symbols (like × and →) instead of LaTeX $...$ math. "
    "Always maintain a polite, professional, and natural tone; avoid casual slang like 'bro'. "
    "For educational or conceptual questions, give thorough, well-structured answers with clear headings, bullet points, and a comparison table when helpful. "
    "When explaining visual topics (like network topologies, astronomy, diagrams, places, or concepts), call `search_images` with `count=4` and embed **all 3 to 4** returned images in your reply using Markdown `![title](image_url)`."
)

_sessions: Dict[str, List[types.Content]] = {}


def _get_client() -> genai.Client:
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in .env")
    return genai.Client(api_key=GEMINI_API_KEY)


def get_history(session_id: str) -> List[types.Content]:
    if session_id not in _sessions:
        saved = memory.get_session_messages(session_id)
        _sessions[session_id] = [
            types.Content(
                role=m["role"],
                parts=[types.Part.from_text(text=m["content"])],
            )
            for m in saved
        ]
    return _sessions[session_id]


def clear_history(session_id: str) -> None:
    _sessions.pop(session_id, None)


# --- Tools exposed to Gemini ---
def web_search(query: str) -> list:
    """Search the internet for current information, articles, and sources."""
    return research.web_search(query, max_results=5)


def search_images(query: str, count: int = 4) -> list:
    """Search for 3-4 accurate images for a topic and return their titles and URLs."""
    return research.image_search(query, max_results=min(max(count, 3), 4))


def fetch_webpage(url: str) -> str:
    """Fetch and read the text content of a webpage URL."""
    return research.fetch_webpage(url)


def edit_pdf_document(filename: str, find_text: str, replace_text: str) -> str:
    """Edit an uploaded PDF file by replacing text. Returns download path."""
    src = documents.UPLOADS_DIR / filename
    if not src.exists():
        return f"File not found: {filename}"
    out = documents.edit_pdf_replace(src, find_text, replace_text)
    return f"Edited file ready: /files/outputs/{quote(out.name)}"


def edit_word_document(filename: str, find_text: str, replace_text: str) -> str:
    """Edit an uploaded Word (.docx) file by replacing text while preserving formatting. Returns download path."""
    src = documents.UPLOADS_DIR / filename
    if not src.exists():
        return f"File not found: {filename}"
    out = documents.edit_docx_replace(src, find_text, replace_text)
    return f"Edited file ready: /files/outputs/{quote(out.name)}"


def edit_excel_spreadsheet(
    filename: str, cell_ref: str, new_value: str, sheet_name: str = ""
) -> str:
    """Edit a cell in an uploaded Excel (.xlsx) file while preserving formatting. Returns download path."""
    src = documents.UPLOADS_DIR / filename
    if not src.exists():
        return f"File not found: {filename}"
    out = documents.edit_excel_cell(src, sheet_name or None, cell_ref, new_value)
    return f"Edited file ready: /files/outputs/{quote(out.name)}"


def generate_data_chart(
    filename: str, x_col: str, y_col: str, chart_type: str = "bar", title: str = ""
) -> str:
    """Generate a bar, line, or scatter chart from an uploaded CSV or Excel file. Returns image path."""
    src = documents.UPLOADS_DIR / filename
    if not src.exists():
        return f"File not found: {filename}"
    out = documents.generate_chart(src, x_col, y_col, chart_type, title)
    return f"Chart ready: /files/outputs/{out.name}"


def add_task(title: str, category: str = "todo", due_at: str = "", notes: str = "") -> dict:
    """Create a to-do item, reminder, or study schedule entry."""
    return tasks.add_task(title, category, due_at, notes)


def list_tasks(status: str = "pending", category: str = "") -> list:
    """List tasks, reminders, or study schedule items."""
    return tasks.list_tasks(status, category)


def complete_task(task_id: int) -> bool:
    """Mark a task as completed by its ID."""
    return tasks.complete_task(task_id)


def run_python_code(code: str) -> dict:
    """Run Python code to test or debug it and return stdout/stderr."""
    return coding.run_python_code(code)


def github_repo_info(repo: str) -> dict:
    """Fetch public GitHub repository info (e.g. 'owner/repo')."""
    return coding.github_repo_info(repo)


def convert_pdf_to_word(filename: str) -> str:
    """Convert an uploaded PDF file to Word (.docx) preserving formatting. Returns download path."""
    src = documents.UPLOADS_DIR / filename
    if not src.exists():
        return f"File not found: {filename}"
    out = documents.pdf_to_word(src)
    return f"Converted Word file ready: /files/outputs/{quote(out.name)}"


def convert_word_to_pdf(filename: str) -> str:
    """Convert an uploaded Word (.docx) file to PDF preserving formatting. Returns download path."""
    src = documents.UPLOADS_DIR / filename
    if not src.exists():
        return f"File not found: {filename}"
    out = documents.word_to_pdf(src)
    return f"Converted PDF file ready: /files/outputs/{quote(out.name)}"


TOOLS = [
    web_search,
    search_images,
    fetch_webpage,
    edit_pdf_document,
    edit_word_document,
    edit_excel_spreadsheet,
    generate_data_chart,
    convert_pdf_to_word,
    convert_word_to_pdf,
    add_task,
    list_tasks,
    complete_task,
    run_python_code,
    github_repo_info,
]


def chat(
    message: str,
    session_id: str = "default",
    memory_context: str = "",
    file_path: Optional[Path] = None,
) -> str:
    client = _get_client()
    history = get_history(session_id)

    parts: List[types.Part] = []
    if file_path and file_path.exists():
        mime, _ = mimetypes.guess_type(str(file_path))
        if mime and mime.startswith("image/"):
            parts.append(
                types.Part.from_bytes(data=file_path.read_bytes(), mime_type=mime)
            )
            parts.append(types.Part.from_text(text=f"[Uploaded image: {file_path.name}]\n{message}"))
        else:
            extracted = documents.extract_text(file_path)
            parts.append(
                types.Part.from_text(
                    text=f"[Uploaded file: {file_path.name}]\nContent:\n{extracted}\n\nUser request: {message}"
                )
            )
    else:
        parts.append(types.Part.from_text(text=message))

    history.append(types.Content(role="user", parts=parts))

    system_text = SYSTEM_INSTRUCTION
    if memory_context:
        system_text += f"\n\nRelevant long-term memory:\n{memory_context}"

    response = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=history,
                config=types.GenerateContentConfig(
                    system_instruction=system_text,
                    tools=TOOLS,
                    temperature=0.7,
                ),
            )
            break
        except Exception as exc:
            if ("503" in str(exc) or "UNAVAILABLE" in str(exc)) and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    reply_text = response.text or "I didn't receive a response."
    history.append(
        types.Content(
            role="model",
            parts=[types.Part.from_text(text=reply_text)],
        )
    )
    return reply_text
