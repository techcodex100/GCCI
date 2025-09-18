from fastapi import FastAPI, UploadFile, File
import pdfplumber
import io
import re

app = FastAPI(title="GCCI Certificate Extractor")

# ---- Regex patterns (made flexible for line breaks) ----
FIELD_PATTERNS = {
    "exporter": r"(ABC.*?Ahmedabad, India)",
    "exporter_code": r"(\d{6,})",
    "consignee": r"(XYZ.*?India)",
    "product_details": r"(ABC-.*?\d+\s+Cartons)",
    "description": r"containing\s*(.*?)\s*\(HS Code",
    "hs_code": r"HS Code[:\s]*([0-9]+)",
    "origin": r"Wholly\s+Obtained\s+in\s+([A-Za-z]+)",
    "weight": r"(\d+)\s*Kgs",
    "invoice_no": r"Invoice\s*No[:\s]*([A-Z0-9/\-]+)",
    "date": r"dated\s*([0-9]{2}\.[0-9]{2}\.[0-9]{4})"
}

def clean_text(text: str) -> str:
    """Normalize PDF text for regex extraction."""
    # Merge broken words like "T- Shirts" → "T-Shirts"
    text = text.replace("T- ", "T-")
    # Collapse multiple spaces/newlines into single space
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def extract_form_data(pdf_bytes: bytes):
    """Extract form data using regex from PDF text."""
    data = {}
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        full_text = ""
        for page in pdf.pages:
            text = page.extract_text() or ""
            full_text += " " + text

        full_text = clean_text(full_text)

        # Apply regex patterns
        for field, pattern in FIELD_PATTERNS.items():
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                data[field] = match.group(1).strip()
            else:
                # fallback: try to extract nearest word
                data[field] = "Not Found"

    return data


@app.post("/extract")
async def extract_pdf(file: UploadFile = File(...)):
    """API endpoint to extract GCCI Certificate data from uploaded PDF."""
    try:
        pdf_bytes = await file.read()
        extracted_data = extract_form_data(pdf_bytes)
        return {"status": "success", "data": extracted_data}
    except Exception as e:
        return {"status": "error", "message": str(e)}
