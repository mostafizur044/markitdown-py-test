#!/usr/bin/env python3
"""
MarkItDown API Service
A FastAPI web service for converting documents to Markdown using Microsoft's MarkItDown library.

Install dependencies (uv):
uv venv
uv sync

Run the server:
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload

API Documentation available at: http://localhost:8000/docs
"""

import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from io import BytesIO

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import MarkItDown
try:
    from markitdown import MarkItDown
    logger.info("✅ MarkItDown imported successfully")
except ImportError as e:
    logger.error("❌ Failed to import MarkItDown. Install with: pip install 'markitdown[all]'")
    raise

# AI-related features intentionally disabled for this test project

# FastAPI app
app = FastAPI(
    title="MarkItDown API",
    description="Convert various document formats to Markdown using Microsoft's MarkItDown library",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Response models
class ConversionResponse(BaseModel):
    success: bool
    markdown_content: str
    metadata: Dict[str, Any]
    file_info: Dict[str, Any]
    processing_info: Dict[str, Any]

class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    details: Optional[Dict[str, Any]] = None

class HealthResponse(BaseModel):
    status: str
    version: str
    features: Dict[str, bool]

# Supported file extensions
SUPPORTED_EXTENSIONS = {
    '.txt', '.md', '.pdf', '.docx', '.doc', '.pptx', '.ppt', 
    '.xlsx', '.xls', '.html', '.htm', '.csv', '.json', '.xml',
    '.zip', '.epub', '.jpg', '.jpeg', '.png', '.gif', '.bmp',
    '.wav', '.mp3', '.m4a'
}

def get_markitdown_instance() -> MarkItDown:
    """Create MarkItDown instance with specified configuration."""
    config = {}
    config["enable_plugins"] = True

    return MarkItDown(**config)

@app.get("/supported-formats")
async def get_supported_formats():
    """Get list of supported file formats."""
    formats = {
        "documents": [".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls"],
        "web": [".html", ".htm"],
        "data": [".csv", ".json", ".xml"],
        "text": [".txt", ".md"],
        "images": [".jpg", ".jpeg", ".png", ".gif", ".bmp"],
        "audio": [".wav", ".mp3", ".m4a"],
        "archives": [".zip"],
        "ebooks": [".epub"]
    }
    
    return {
        "supported_extensions": list(SUPPORTED_EXTENSIONS),
        "categories": formats,
        "total_formats": len(SUPPORTED_EXTENSIONS)
    }

@app.post("/convert", response_model=ConversionResponse)
async def convert_file(
    file: UploadFile = File(...),
    return_metadata: bool = Form(True),
    max_file_size_mb: int = Form(50)
):
    """
    Convert uploaded file to Markdown.
    
    Parameters:
    - file: The file to convert
    - return_metadata: Include file metadata in response
    - max_file_size_mb: Maximum file size in MB
    """
    
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file format: {file_extension}. Supported formats: {list(SUPPORTED_EXTENSIONS)}"
        )
    
    # Check file size
    content = await file.read()
    file_size_mb = len(content) / (1024 * 1024)
    
    if file_size_mb > max_file_size_mb:
        raise HTTPException(
            status_code=413,
            detail=f"File too large: {file_size_mb:.2f}MB. Maximum allowed: {max_file_size_mb}MB"
        )
    
    try:
        # Create MarkItDown instance with specified configuration
        md = get_markitdown_instance()
        
        # Process file using stream conversion
        content_stream = BytesIO(content)
        result = md.convert_stream(content_stream, file_extension=file_extension)
        
        # Prepare response
        file_info = {
            "filename": file.filename,
            "size_bytes": len(content),
            "size_mb": round(file_size_mb, 2),
            "extension": file_extension,
            "content_type": file.content_type
        }
        
        processing_info = {
            "output_length": len(result.text_content),
            "output_lines": len(result.text_content.splitlines())
        }
        
        metadata = {}
        if return_metadata and hasattr(result, 'metadata') and result.metadata:
            metadata = result.metadata
        
        return ConversionResponse(
            success=True,
            markdown_content=result.text_content,
            metadata=metadata,
            file_info=file_info,
            processing_info=processing_info
        )
        
    except Exception as e:
        logger.error(f"Conversion failed for {file.filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Conversion failed: {str(e)}"
        )

@app.post("/convert-batch")
async def convert_batch_files(
    files: List[UploadFile] = File(...),
    max_files: int = Form(10),
    max_file_size_mb: int = Form(50)
):
    
    if len(files) > max_files:
        raise HTTPException(
            status_code=400,
            detail=f"Too many files: {len(files)}. Maximum allowed: {max_files}"
        )
    
    results = []
    md = get_markitdown_instance()
    
    for file in files:
        try:
            if not file.filename:
                results.append({
                    "filename": "unknown",
                    "success": False,
                    "error": "No filename provided"
                })
                continue
            
            file_extension = Path(file.filename).suffix.lower()
            if file_extension not in SUPPORTED_EXTENSIONS:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "error": f"Unsupported file format: {file_extension}"
                })
                continue
            
            content = await file.read()
            file_size_mb = len(content) / (1024 * 1024)
            
            if file_size_mb > max_file_size_mb:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "error": f"File too large: {file_size_mb:.2f}MB"
                })
                continue
            
            # Convert file
            content_stream = BytesIO(content)
            result = md.convert_stream(content_stream, file_extension=file_extension)
            
            results.append({
                "filename": file.filename,
                "success": True,
                "markdown_content": result.text_content,
                "file_info": {
                    "size_bytes": len(content),
                    "size_mb": round(file_size_mb, 2),
                    "extension": file_extension
                },
                "output_info": {
                    "length": len(result.text_content),
                    "lines": len(result.text_content.splitlines())
                }
            })
            
        except Exception as e:
            results.append({
                "filename": file.filename,
                "success": False,
                "error": str(e)
            })
    
    successful_conversions = sum(1 for r in results if r["success"])
    
    return {
        "success": True,
        "total_files": len(files),
        "successful_conversions": successful_conversions,
        "failed_conversions": len(files) - successful_conversions,
        "results": results
    }

@app.post("/convert-url")
async def convert_url(
    url: str = Form(...),
):
    """
    Convert content from URL to Markdown.
    Currently supports YouTube URLs and web pages.
    """
    
    try:
        md = get_markitdown_instance()
        
        result = md.convert(url)
        
        return {
            "success": True,
            "url": url,
            "markdown_content": result.text_content,
            "processing_info": {
                "output_length": len(result.text_content),
                "output_lines": len(result.text_content.splitlines())
            }
        }
        
    except Exception as e:
        logger.error(f"URL conversion failed for {url}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"URL conversion failed: {str(e)}"
        )

@app.post("/convert-raw", response_class=PlainTextResponse)
async def convert_file_raw(
    file: UploadFile = File(...),
):
    """
    Convert file and return raw Markdown content (useful for direct consumption).
    """
    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file format: {file_extension}")
    
    try:
        content = await file.read()
        
        md = get_markitdown_instance()
        
        content_stream = BytesIO(content)
        result = md.convert_stream(content_stream, file_extension=file_extension)
        
        return result.text_content
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Conversion failed: {str(e)}")


# CLI runner
def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = True):
    """Run the API server."""
    uvicorn.run("main:app", host=host, port=port, reload=reload)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="MarkItDown API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--no-reload", action="store_true", help="Disable auto-reload")
    
    args = parser.parse_args()
    
    print("🚀 Starting MarkItDown API Server")
    
    run_server(
        host=args.host,
        port=args.port,
        reload=not args.no_reload
    )