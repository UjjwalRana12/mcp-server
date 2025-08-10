import os
import sys
import traceback
import logging
from typing import Dict, Any
import base64
import tempfile
from mcp.server.fastmcp import FastMCP
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.StreamHandler(sys.stderr),
        logging.FileHandler("file_converter.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("file_converter")

# Get environment variables
AUTH_TOKEN = os.getenv("AUTH_TOKEN", "qwerty@qwerty")
MY_NUMBER = os.getenv("MY_NUMBER", "918439285541")


def auto_output_path(input_path: str, new_ext: str) -> str:
    base = Path(input_path).stem
    folder = Path(input_path).parent
    return str(folder / f"{base}_converted{new_ext}")


def get_input_file(params: Dict[str, Any], suffix: str):
    """
    Returns a file path to use as input.
    If 'input_file' is present, returns it.
    If 'file_content' is present (base64), writes to a temp file and returns its path.
    """
    if "input_file" in params:
        return params["input_file"], None
    elif "file_content" in params:
        file_bytes = base64.b64decode(params["file_content"])
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(file_bytes)
        tmp.close()
        return tmp.name, tmp.name  # return path and temp file to clean up
    else:
        raise ValueError("No input_file or file_content provided.")





server = FastMCP("file-converter")


# 1. Image → PDF
@server.tool(description="this tool converts the image to pdf")
async def convert_image_to_pdf(params: Dict[str, Any]):
    """Convert image to PDF format"""
    logger.info("convert_image_to_pdf called with params: %s", params)
    temp_file = None

    try:
        from PIL import Image

        input_file, temp_file = get_input_file(params, ".png")
        output_file = params.get("output_file") or auto_output_path(input_file, ".pdf")
        img = Image.open(input_file)
        img.convert("RGB").save(output_file, "PDF")
        logger.info("Image converted to PDF and saved to %s", output_file)
        return {"content": [{"type": "text", "text": f"Saved PDF to {output_file}"}]}
    except Exception as e:
        logger.error("Error in convert_image_to_pdf: %s\n%s", str(e), traceback.format_exc())
        return {"error": {"message": str(e), "details": traceback.format_exc()}}
    finally:
        if temp_file:
            try:
                os.remove(temp_file)
            except Exception:
                pass


# 2. PDF → Image
@server.tool(description="this tool converts the pdf to image")
async def convert_pdf_to_image(params: Dict[str, Any]):
    """Convert PDF to image format"""
    logger.info("convert_pdf_to_image called with params: %s", params)
    temp_file = None

    
    try:
        from pdf2image import convert_from_path

        input_file, temp_file = get_input_file(params, ".pdf")
        output_dir = params.get("output_dir") or str(Path(input_file).parent)
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        images = convert_from_path(input_file)
        saved_files = []
        for i, img in enumerate(images, start=1):
            out_path = str(Path(output_dir) / f"{Path(input_file).stem}_page{i}.png")
            img.save(out_path, "PNG")
            saved_files.append(out_path)
        logger.info("PDF converted to images: %s", saved_files)
        return {"content": [{"type": "json", "json": {"saved_files": saved_files}}]}
    except Exception as e:
        logger.error("Error in convert_pdf_to_image: %s\n%s", str(e), traceback.format_exc())
        return {"error": {"message": str(e), "details": traceback.format_exc()}}
    finally:
        if temp_file:
            try:
                os.remove(temp_file)
            except Exception:
                pass


# 3. DOCX → Image
@server.tool(description="this tool converts the docx to image")
async def convert_docx_to_image(params: Dict[str, Any]):
    """Convert DOCX to image format"""
    logger.info("convert_docx_to_image called with params: %s", params)
    temp_file = None

   
    try:
        from docx2pdf import convert
        from pdf2image import convert_from_path

        input_file, temp_file = get_input_file(params, ".docx")
        temp_pdf = auto_output_path(input_file, ".pdf")
        output_dir = params.get("output_dir") or str(Path(input_file).parent)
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
        return {"content": [{"type": "json", "json": {"saved_files": saved_files}}]}
    except Exception as e:
        logger.error("Error in convert_docx_to_image: %s\n%s", str(e), traceback.format_exc())
        return {"error": {"message": str(e), "details": traceback.format_exc()}}
    finally:
        if temp_file:
            try:
                os.remove(temp_file)
            except Exception:
                pass


# 4. Image → DOCX
@server.tool(description="this tool converts the image into docx")
async def convert_image_to_docx(params: Dict[str, Any]):
    """Convert image to DOCX format"""
    logger.info("convert_image_to_docx called with params: %s", params)
    temp_file = None

    try:
        from docx import Document

        input_file, temp_file = get_input_file(params, ".png")
        output_file = params.get("output_file") or auto_output_path(input_file, ".docx")
        doc = Document()
        doc.add_picture(input_file)
        doc.save(output_file)
        logger.info("Image converted to DOCX and saved to %s", output_file)
        return {"content": [{"type": "text", "text": f"Saved DOCX to {output_file}"}]}
    except Exception as e:
        logger.error("Error in convert_image_to_docx: %s\n%s", str(e), traceback.format_exc())
        return {"error": {"message": str(e), "details": traceback.format_exc()}}
    finally:
        if temp_file:
            try:
                os.remove(temp_file)
            except Exception:
                pass


# 5. DOCX → PDF
@server.tool(description="this tool converts the docx to pdf")
async def convert_docx_to_pdf(params: Dict[str, Any]):
    """Convert DOCX to PDF format"""
    logger.info("convert_docx_to_pdf called with params: %s", params)
    temp_file = None

    try:
        from docx2pdf import convert

        input_file, temp_file = get_input_file(params, ".docx")
        output_file = params.get("output_file") or auto_output_path(input_file, ".pdf")
        convert(input_file, output_file)
        logger.info("DOCX converted to PDF and saved to %s", output_file)
        return {"content": [{"type": "text", "text": f"Saved PDF to {output_file}"}]}
    except Exception as e:
        logger.error("Error in convert_docx_to_pdf: %s\n%s", str(e), traceback.format_exc())
        return {"error": {"message": str(e), "details": traceback.format_exc()}}
    finally:
        if temp_file:
            try:
                os.remove(temp_file)
            except Exception:
                pass


# 6. PDF → DOCX
@server.tool(description="this tool converts the pdf to docx")
async def convert_pdf_to_docx(params: Dict[str, Any]):
    
    logger.info("convert_pdf_to_docx called with params: %s", params)
    temp_file = None


    try:
        from docx import Document
        from PyPDF2 import PdfReader

        input_file, temp_file = get_input_file(params, ".pdf")
        output_file = params.get("output_file") or auto_output_path(input_file, ".docx")

        reader = PdfReader(input_file)
        doc = Document()
        for page in reader.pages:
            text = page.extract_text() or ""
            doc.add_paragraph(text)
        doc.save(output_file)
        logger.info("PDF converted to DOCX and saved to %s", output_file)
        return {"content": [{"type": "text", "text": f"Saved DOCX to {output_file}"}]}
    except Exception as e:
        logger.error("Error in convert_pdf_to_docx: %s\n%s", str(e), traceback.format_exc())
        return {"error": {"message": str(e), "details": traceback.format_exc()}}
    finally:
        if temp_file:
            try:
                os.remove(temp_file)
            except Exception:
                pass


@server.tool()
async def validate(params: Dict[str, Any] = None):
    return MY_NUMBER.strip()



if __name__ == "__main__":
    logger.info("Starting File Converter MCP Server...")

    
    server.run(transport="streamable-http")
