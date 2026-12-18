from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pypdf import PdfReader
from docx import Document
import openpyxl
import fitz  # PyMuPDF
from backend.config import DATA_DIR

UPLOADS_DIR = DATA_DIR / "uploads"
OUTPUTS_DIR = DATA_DIR / "outputs"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)


def extract_text(file_path: Path, max_chars: int = 12000) -> str:
    """Extract readable text/summary from PDF, Word, Excel, CSV, or plain text."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(file_path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)[:max_chars]

    if suffix == ".docx":
        doc = Document(str(file_path))
        paras = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paras)[:max_chars]

    if suffix in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
        return (
            f"Columns: {list(df.columns)}\nShape: {df.shape}\n\n"
            f"Preview:\n{df.head(20).to_string()}"
        )[:max_chars]

    if suffix == ".csv":
        df = pd.read_csv(file_path)
        return (
            f"Columns: {list(df.columns)}\nShape: {df.shape}\n\n"
            f"Preview:\n{df.head(20).to_string()}"
        )[:max_chars]

    return file_path.read_text(encoding="utf-8", errors="ignore")[:max_chars]


def edit_pdf_replace(file_path: Path, find_text: str, replace_text: str) -> Path:
    """Replace text in a PDF file while preserving original font size and color."""
    doc = fitz.open(str(file_path))
    for page in doc:
        spans_to_insert = []
        for block in page.get_text("dict").get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    if find_text in span.get("text", ""):
                        c = span.get("color", 0)
                        rgb = (((c >> 16) & 255) / 255.0, ((c >> 8) & 255) / 255.0, (c & 255) / 255.0)
                        fname = span.get("font", "").lower()
                        fontname = "tiro" if ("times" in fname or "serif" in fname or "roman" in fname) else "helv"
                        spans_to_insert.append((
                            fitz.Rect(span["bbox"]),
                            span["origin"],
                            span["text"].replace(find_text, replace_text),
                            span.get("size", 11),
                            rgb,
                            fontname,
                        ))
        if spans_to_insert:
            for rect, _, _, _, _, _ in spans_to_insert:
                page.add_redact_annot(rect, fill=(1, 1, 1))
            page.apply_redactions()
            for _, origin, new_txt, size, rgb, fontname in spans_to_insert:
                page.insert_text(origin, new_txt, fontsize=size, color=rgb, fontname=fontname)
        else:
            areas = page.search_for(find_text)
            for rect in areas:
                page.add_redact_annot(rect, text=replace_text, fill=(1, 1, 1))
            if areas:
                page.apply_redactions()
    out_path = OUTPUTS_DIR / f"edited_{file_path.name}"
    doc.save(str(out_path))
    doc.close()
    return out_path


def edit_docx_replace(file_path: Path, find_text: str, replace_text: str) -> Path:
    """Replace text in a Word (.docx) file while preserving run formatting."""
    doc = Document(str(file_path))
    for p in doc.paragraphs:
        for run in p.runs:
            if find_text in run.text:
                run.text = run.text.replace(find_text, replace_text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for run in p.runs:
                        if find_text in run.text:
                            run.text = run.text.replace(find_text, replace_text)
    out_path = OUTPUTS_DIR / f"edited_{file_path.name}"
    doc.save(str(out_path))
    return out_path


def edit_excel_cell(
    file_path: Path, sheet_name: Optional[str], cell_ref: str, new_value: str
) -> Path:
    """Edit a cell in an Excel (.xlsx) file while preserving formatting."""
    wb = openpyxl.load_workbook(str(file_path))
    ws = wb[sheet_name] if sheet_name and sheet_name in wb.sheetnames else wb.active
    ws[cell_ref].value = new_value
    out_path = OUTPUTS_DIR / f"edited_{file_path.name}"
    wb.save(str(out_path))
    return out_path


def generate_chart(
    file_path: Path, x_col: str, y_col: str, chart_type: str = "bar", title: str = ""
) -> Path:
    """Generate a chart from a CSV or Excel file and save as PNG."""
    df = pd.read_csv(file_path) if file_path.suffix.lower() == ".csv" else pd.read_excel(file_path)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if chart_type == "line":
        df.plot(x=x_col, y=y_col, kind="line", ax=ax, title=title or f"{y_col} vs {x_col}")
    elif chart_type == "scatter":
        df.plot(x=x_col, y=y_col, kind="scatter", ax=ax, title=title or f"{y_col} vs {x_col}")
    else:
        df.plot(x=x_col, y=y_col, kind="bar", ax=ax, title=title or f"{y_col} vs {x_col}")
    plt.tight_layout()
    out_path = OUTPUTS_DIR / f"chart_{file_path.stem}.png"
    fig.savefig(str(out_path), dpi=150)
    plt.close(fig)
    return out_path


def pdf_to_word(file_path: Path) -> Path:
    """Convert a PDF file to Word (.docx) using Microsoft Word if available, else pdf2docx."""
    out_path = OUTPUTS_DIR / f"{file_path.stem}.docx"
    try:
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(file_path.resolve()), ConfirmConversions=False)
        doc.SaveAs2(str(out_path.resolve()), FileFormat=16)  # 16 = wdFormatDocumentDefault (.docx)
        doc.Close(False)
        word.Quit()
        return out_path
    except Exception:
        from pdf2docx import Converter
        cv = Converter(str(file_path))
        cv.convert(str(out_path))
        cv.close()
        return out_path


def word_to_pdf(file_path: Path) -> Path:
    """Convert a Word (.docx) file to PDF while preserving layout and formatting."""
    from docx2pdf import convert
    out_path = OUTPUTS_DIR / f"{file_path.stem}.pdf"
    convert(str(file_path), str(out_path))
    return out_path
