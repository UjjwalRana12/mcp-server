from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
import uvicorn
import os
import sys
import traceback
import logging
import base64
import tempfile
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI(title="File Converter API", version="1.0.0")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("file_converter")

# Get environment variables
AUTH_TOKEN = os.getenv("AUTH_TOKEN", "qwerty@qwerty")
MY_NUMBER = os.getenv("MY_NUMBER", "918439285541")

def auto_output_path(input_path: str, new_ext: str) -> str:
    base = Path(input_path).stem
    folder = Path(input_path).parent
    return str(folder / f"{base}_converted{new_ext}")

def get_input_file_from_base64(file_content: str, suffix: str):
    """Write base64 content to temp file"""
    file_bytes = base64.b64decode(file_content)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(file_bytes)
    tmp.close()
    return tmp.name, tmp.name

class ConversionRequest(BaseModel):
    file_content: str  # base64 encoded
    output_file: Optional[str] = None
    output_dir: Optional[str] = None

class ConversionResponse(BaseModel):
    message: Optional[str] = None
    saved_files: Optional[list] = None
    error: Optional[str] = None

@app.get("/validate")
async def validate():
    """Returns server owner's phone number in {country_code}{number} format"""
    return {"phone_number": MY_NUMBER}

@app.post("/convert/image-to-pdf", response_model=ConversionResponse)
async def convert_image_to_pdf_endpoint(request: ConversionRequest):
    """Convert image to PDF format"""
    temp_file = None
    try:
        from PIL import Image
        input_file, temp_file = get_input_file_from_base64(request.file_content, ".png")
        output_file = request.output_file or auto_output_path(input_file, ".pdf")
        
        img = Image.open(input_file)
        img.convert("RGB").save(output_file, "PDF")
        logger.info("Image converted to PDF and saved to %s", output_file)
        
        return ConversionResponse(message=f"Saved PDF to {output_file}")
    except Exception as e:
        logger.error("Error in convert_image_to_pdf: %s", str(e))
        return ConversionResponse(error=str(e))
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except: pass

@app.post("/convert/pdf-to-image", response_model=ConversionResponse)
async def convert_pdf_to_image_endpoint(request: ConversionRequest):
    """Convert PDF to image format"""
    temp_file = None
    try:
        from pdf2image import convert_from_path
        input_file, temp_file = get_input_file_from_base64(request.file_content, ".pdf")
        output_dir = request.output_dir or str(Path(input_file).parent)
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        images = convert_from_path(input_file)
        saved_files = []
        for i, img in enumerate(images, start=1):
            out_path = str(Path(output_dir) / f"{Path(input_file).stem}_page{i}.png")
            img.save(out_path, "PNG")
            saved_files.append(out_path)
        
        logger.info("PDF converted to images: %s", saved_files)
        return ConversionResponse(saved_files=saved_files)
    except Exception as e:
        logger.error("Error in convert_pdf_to_image: %s", str(e))
        return ConversionResponse(error=str(e))
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except: pass

@app.post("/convert/docx-to-image", response_model=ConversionResponse)
async def convert_docx_to_image_endpoint(request: ConversionRequest):
    """Convert DOCX to image format"""
    temp_file = None
    try:
        from docx2pdf import convert
        from pdf2image import convert_from_path

        input_file, temp_file = get_input_file_from_base64(request.file_content, ".docx")
        temp_pdf = auto_output_path(input_file, ".pdf")
        output_dir = request.output_dir or str(Path(input_file).parent)
        os.makedirs(output_dir, exist_ok=True)

        convert(input_file, temp_pdf)
        images = convert_from_path(temp_pdf)
        saved_files = []
        for i, img in enumerate(images, start=1):
            out_path = str(Path(output_dir) / f"{Path(input_file).stem}_page{i}.png")
            img.save(out_path, "PNG")
            saved_files.append(out_path)

        os.remove(temp_pdf)
        logger.info("DOCX converted to images: %s", saved_files)
        return ConversionResponse(saved_files=saved_files)
    except Exception as e:
        logger.error("Error in convert_docx_to_image: %s", str(e))
        return ConversionResponse(error=str(e))
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except: pass

@app.post("/convert/image-to-docx", response_model=ConversionResponse)
async def convert_image_to_docx_endpoint(request: ConversionRequest):
    """Convert image to DOCX format"""
    temp_file = None
    try:
        from docx import Document
        input_file, temp_file = get_input_file_from_base64(request.file_content, ".png")
        output_file = request.output_file or auto_output_path(input_file, ".docx")
        
        doc = Document()
        doc.add_picture(input_file)
        doc.save(output_file)
        logger.info("Image converted to DOCX and saved to %s", output_file)
        
        return ConversionResponse(message=f"Saved DOCX to {output_file}")
    except Exception as e:
        logger.error("Error in convert_image_to_docx: %s", str(e))
        return ConversionResponse(error=str(e))
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except: pass

@app.post("/convert/docx-to-pdf", response_model=ConversionResponse)
async def convert_docx_to_pdf_endpoint(request: ConversionRequest):
    """Convert DOCX to PDF format"""
    temp_file = None
    try:
        from docx2pdf import convert
        input_file, temp_file = get_input_file_from_base64(request.file_content, ".docx")
        output_file = request.output_file or auto_output_path(input_file, ".pdf")
        
        convert(input_file, output_file)
        logger.info("DOCX converted to PDF and saved to %s", output_file)
        
        return ConversionResponse(message=f"Saved PDF to {output_file}")
    except Exception as e:
        logger.error("Error in convert_docx_to_pdf: %s", str(e))
        return ConversionResponse(error=str(e))
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except: pass

@app.post("/convert/pdf-to-docx", response_model=ConversionResponse)
async def convert_pdf_to_docx_endpoint(request: ConversionRequest):
    """Convert PDF to DOCX format"""
    temp_file = None
    try:
        from docx import Document
        from PyPDF2 import PdfReader

        input_file, temp_file = get_input_file_from_base64(request.file_content, ".pdf")
        output_file = request.output_file or auto_output_path(input_file, ".docx")

        reader = PdfReader(input_file)
        doc = Document()
        for page in reader.pages:
            text = page.extract_text() or ""
            doc.add_paragraph(text)
        doc.save(output_file)
        logger.info("PDF converted to DOCX and saved to %s", output_file)
        
        return ConversionResponse(message=f"Saved DOCX to {output_file}")
    except Exception as e:
        logger.error("Error in convert_pdf_to_docx: %s", str(e))
        return ConversionResponse(error=str(e))
    finally:
        if temp_file:
            try: os.remove(temp_file)
            except: pass

# Health check endpoint
@app.get("/mcp")
async def health_check():
    
    return {"status": "healthy", "service": "File Converter API"}

if __name__ == "__main__":
    logger.info("Starting File Converter Production Server...")
    logger.info(f"Phone Number: {MY_NUMBER}")
    # For development without SSL
    uvicorn.run(app, host="0.0.0.0", port=8080)