import os
import sys
import traceback
import logging
from typing import Dict, Any, Optional, List
import base64
import tempfile

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.StreamHandler(sys.stderr),
        logging.FileHandler("file_converter.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("file_converter")

app = FastAPI()

def auto_output_path(input_path: str, new_ext: str) -> str:
    base = Path(input_path).stem
    folder = Path(input_path).parent
    return str(folder / f"{base}_converted{new_ext}")

def get_input_file(input_file: Optional[UploadFile], file_content: Optional[str], suffix: str):
    """
    Returns a file path to use as input.
    If input_file is present, saves it to a temp file and returns its path.
    If file_content is present (base64), writes to a temp file and returns its path.
    """
    if input_file:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(input_file.file.read())
        tmp.close()
        return tmp.name, tmp.name
    elif file_content:
        file_bytes = base64.b64decode(file_content)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(file_bytes)
        tmp.close()
        return tmp.name, tmp.name
    else:
        raise ValueError("No input_file or file_content provided.")

class ConvertResponse(BaseModel):
    message: Optional[str] = None
    saved_files: Optional[List[str]] = None
    error: Optional[str] = None
    details: Optional[str] = None

@app.post("/convert/image-to-pdf", response_model=ConvertResponse)
async def convert_image_to_pdf(
    input_file: Optional[UploadFile] = File(None),
    file_content: Optional[str] = Form(None),
    output_file: Optional[str] = Form(None)
):
    temp_file = None
    try:
        from PIL import Image
        input_path, temp_file = get_input_file(input_file, file_content, ".png")
        output_path = output_file or auto_output_path(input_path, ".pdf")
        img = Image.open(input_path)
        img.convert("RGB").save(output_path, "PDF")
        logger.info("Image converted to PDF and saved to %s", output_path)
        return ConvertResponse(message=f"Saved PDF to {output_path}")
    except Exception as e:
        logger.error("Error in convert_image_to_pdf: %s\n%s", str(e), traceback.format_exc())
        return ConvertResponse(error=str(e), details=traceback.format_exc())
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except Exception: pass

@app.post("/convert/pdf-to-image", response_model=ConvertResponse)
async def convert_pdf_to_image(
    input_file: Optional[UploadFile] = File(None),
    file_content: Optional[str] = Form(None),
    output_dir: Optional[str] = Form(None)
):
    temp_file = None
    try:
        from pdf2image import convert_from_path
        input_path, temp_file = get_input_file(input_file, file_content, ".pdf")
        # Use a default directory if output_dir is not provided or is invalid
        if not output_dir or output_dir.lower() == "string":
            output_dir = str(Path(input_path).parent)
        os.makedirs(output_dir, exist_ok=True)  # Ensure the directory exists
        images = convert_from_path(input_path)
        saved_files = []
        for i, img in enumerate(images, start=1):
            out_path = str(Path(output_dir) / f"{Path(input_path).stem}_page{i}.png")
            img.save(out_path, "PNG")
            saved_files.append(out_path)
        logger.info("PDF converted to images: %s", saved_files)
        return ConvertResponse(saved_files=saved_files)
    except Exception as e:
        logger.error("Error in convert_pdf_to_image: %s\n%s", str(e), traceback.format_exc())
        return ConvertResponse(error=str(e), details=traceback.format_exc())
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except Exception: pass

@app.post("/convert/docx-to-image", response_model=ConvertResponse)
async def convert_docx_to_image(
    input_file: Optional[UploadFile] = File(None),
    file_content: Optional[str] = Form(None),
    output_dir: Optional[str] = Form(None)
):
    temp_file = None
    try:
        from docx2pdf import convert
        from pdf2image import convert_from_path

        input_path, temp_file = get_input_file(input_file, file_content, ".docx")
        temp_pdf = auto_output_path(input_path, ".pdf")
        output_dir = output_dir or str(Path(input_path).parent)

        convert(input_path, temp_pdf)
        images = convert_from_path(temp_pdf)
        saved_files = []
        for i, img in enumerate(images, start=1):
            out_path = str(Path(output_dir) / f"{Path(input_path).stem}_page{i}.png")
            img.save(out_path, "PNG")
            saved_files.append(out_path)

        os.remove(temp_pdf)
        logger.info("DOCX converted to images: %s", saved_files)
        return ConvertResponse(saved_files=saved_files)
    except Exception as e:
        logger.error("Error in convert_docx_to_image: %s\n%s", str(e), traceback.format_exc())
        return ConvertResponse(error=str(e), details=traceback.format_exc())
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except Exception: pass

@app.post("/convert/image-to-docx", response_model=ConvertResponse)
async def convert_image_to_docx(
    input_file: Optional[UploadFile] = File(None),
    file_content: Optional[str] = Form(None),
    output_file: Optional[str] = Form(None)
):
    temp_file = None
    try:
        from docx import Document
        input_path, temp_file = get_input_file(input_file, file_content, ".png")
        output_path = output_file or auto_output_path(input_path, ".docx")
        doc = Document()
        doc.add_picture(input_path)
        doc.save(output_path)
        logger.info("Image converted to DOCX and saved to %s", output_path)
        return ConvertResponse(message=f"Saved DOCX to {output_path}")
    except Exception as e:
        logger.error("Error in convert_image_to_docx: %s\n%s", str(e), traceback.format_exc())
        return ConvertResponse(error=str(e), details=traceback.format_exc())
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except Exception: pass

@app.post("/convert/docx-to-pdf", response_model=ConvertResponse)
async def convert_docx_to_pdf(
    input_file: Optional[UploadFile] = File(None),
    file_content: Optional[str] = Form(None),
    output_file: Optional[str] = Form(None)
):
    temp_file = None
    try:
        from docx2pdf import convert
        input_path, temp_file = get_input_file(input_file, file_content, ".docx")
        output_path = output_file or auto_output_path(input_path, ".pdf")
        convert(input_path, output_path)
        logger.info("DOCX converted to PDF and saved to %s", output_path)
        return ConvertResponse(message=f"Saved PDF to {output_path}")
    except Exception as e:
        logger.error("Error in convert_docx_to_pdf: %s\n%s", str(e), traceback.format_exc())
        return ConvertResponse(error=str(e), details=traceback.format_exc())
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except Exception: pass

@app.post("/convert/pdf-to-docx", response_model=ConvertResponse)
async def convert_pdf_to_docx(
    input_file: Optional[UploadFile] = File(None),
    file_content: Optional[str] = Form(None),
    output_file: Optional[str] = Form(None)
):
    temp_file = None
    try:
        from docx import Document
        from PyPDF2 import PdfReader

        input_path, temp_file = get_input_file(input_file, file_content, ".pdf")
        output_path = output_file or auto_output_path(input_path, ".docx")

        reader = PdfReader(input_path)
        doc = Document()
        for page in reader.pages:
            text = page.extract_text() or ""
            doc.add_paragraph(text)
        doc.save(output_path)
        logger.info("PDF converted to DOCX and saved to %s", output_path)
        return ConvertResponse(message=f"Saved DOCX to {output_path}")
    except Exception as e:
        logger.error("Error in convert_pdf_to_docx: %s\n%s", str(e), traceback.format_exc())
        return ConvertResponse(error=str(e), details=traceback.format_exc())
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except Exception: pass

@app.get("/validate")
async def validate():
    """
    Returns your phone number in {country_code}{number} format.
    """
    phone_number = "918439285541"
    return {"phone_number": phone_number}