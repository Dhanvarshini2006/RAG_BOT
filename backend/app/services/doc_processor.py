import re
import os
import io
import time
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
import pypdf
import pypdfium2 as pdfium
import docx
import pandas as pd
from PIL import Image
from langchain.text_splitter import RecursiveCharacterTextSplitter
from app.core.config import settings

try:
    import google.generativeai as genai
except ImportError:
    genai = None

try:
    import pdfminer.high_level
except ImportError:
    pdfminer = None


class DocumentProcessor:
    def __init__(self, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None):
        self._explicit_chunk_size = chunk_size
        self._explicit_chunk_overlap = chunk_overlap

    def _get_splitter(self) -> RecursiveCharacterTextSplitter:
        chunk_size = self._explicit_chunk_size if self._explicit_chunk_size is not None else settings.DEFAULT_CHUNK_SIZE
        chunk_overlap = self._explicit_chunk_overlap if self._explicit_chunk_overlap is not None else settings.DEFAULT_CHUNK_OVERLAP
        # Ensure overlap is always strictly smaller than chunk_size
        chunk_size = max(100, int(chunk_size))
        chunk_overlap = max(0, min(int(chunk_overlap), chunk_size - 1))
        return RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )

    def clean_text(self, text: str) -> str:
        """Clean unnecessary whitespace, non-printable characters, and format text."""
        if not text:
            return ""
        # Remove multiple newlines and carriage returns
        text = re.sub(r'[\r\n]+', '\n', text)
        # Remove multiple spaces
        text = re.sub(r'[ \t]+', ' ', text)
        return text.strip()

    def _ocr_page_image_with_gemini(self, pil_image: Image.Image, page_num: int) -> str:
        """Uses Gemini Vision API to OCR a single rendered page image."""
        if not genai or not settings.GEMINI_API_KEY:
            return ""
        try:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            # Use gemini-2.5-flash or gemini-3.6-flash for fast multimodal vision
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            
            # Compress image to fast JPEG format
            buf = io.BytesIO()
            pil_image.save(buf, format="JPEG", quality=80)
            buf.seek(0)
            compressed_img = Image.open(buf)
            
            prompt = (
                f"You are an expert OCR engine. Extract all readable text, tables, headers, lists, "
                f"and numbers from page {page_num} of this document verbatim in Markdown format. "
                f"Do not summarize or omit anything."
            )
            response = model.generate_content([prompt, compressed_img])
            return response.text or ""
        except Exception:
            # Fallback to current stable Gemini Flash Lite model if configured model is unavailable
            try:
                model = genai.GenerativeModel("gemini-3.5-flash-lite")
                response = model.generate_content([prompt, compressed_img])
                return response.text or ""
            except Exception as e2:
                print(f"Gemini OCR failed for page {page_num}: {e2}")
                return ""

    def extract_text_from_pdf(self, file_path: str) -> List[Tuple[int, str]]:
        """
        Extract text from PDF file page by page.
        1. First tries digital text extraction via pypdf.
        2. Falls back to pypdfium2 textpage extraction.
        3. If PDF is scanned (images only, 0 digital text), runs Gemini Multimodal OCR.
        """
        pages = []
        
        # Engine 1: pypdf digital text extraction
        try:
            reader = pypdf.PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                extracted = page.extract_text() or ""
                cleaned = self.clean_text(extracted)
                if cleaned:
                    pages.append((idx + 1, cleaned))
        except Exception as e:
            print(f"pypdf extraction error on {file_path}: {e}")

        # Engine 2: pypdfium2 fallback if pypdf got nothing
        if not pages or sum(len(t) for _, t in pages) < 30:
            pages = []
            try:
                pdf = pdfium.PdfDocument(file_path)
                for idx, page in enumerate(pdf):
                    textpage = page.get_textpage()
                    extracted = textpage.get_text_range() or ""
                    cleaned = self.clean_text(extracted)
                    if cleaned:
                        pages.append((idx + 1, cleaned))
            except Exception as e:
                print(f"pypdfium2 text extraction error on {file_path}: {e}")

        # Engine 3: Scanned PDF Multimodal OCR with Gemini
        total_extracted_chars = sum(len(t) for _, t in pages)
        if total_extracted_chars < 30:
            print(f"PDF {file_path} appears to be a scanned document (0 digital text). Activating Gemini Vision OCR...")
            pages = []
            try:
                pdf = pdfium.PdfDocument(file_path)
                for idx, page in enumerate(pdf):
                    # Render page at 1.2x scale for crisp OCR
                    pil_img = page.render(scale=1.2).to_pil()
                    ocr_text = self._ocr_page_image_with_gemini(pil_img, idx + 1)
                    cleaned = self.clean_text(ocr_text)
                    if cleaned:
                        pages.append((idx + 1, cleaned))
                    # Small delay to respect free tier rate limits
                    time.sleep(0.5)
            except Exception as e:
                print(f"Scanned PDF OCR failed on {file_path}: {e}")

        return pages

    def extract_text_from_docx(self, file_path: str) -> List[Tuple[int, str]]:
        """Extract text from DOCX file including paragraphs and all table contents."""
        doc = docx.Document(file_path)
        full_text = []

        # Extract paragraphs
        for p in doc.paragraphs:
            cleaned = self.clean_text(p.text)
            if cleaned:
                full_text.append(cleaned)

        # Extract tables
        for table in doc.tables:
            for row in table.rows:
                row_cells = [self.clean_text(cell.text) for cell in row.cells if self.clean_text(cell.text)]
                if row_cells:
                    full_text.append(" | ".join(row_cells))

        combined = "\n\n".join(full_text)
        return [(1, combined)] if combined else []

    def extract_text_from_txt(self, file_path: str) -> List[Tuple[int, str]]:
        """Extract text from TXT, MD, or JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='latin-1', errors='ignore') as f:
                content = f.read()

        cleaned = self.clean_text(content)
        return [(1, cleaned)] if cleaned else []

    def extract_text_from_csv(self, file_path: str) -> List[Tuple[int, str]]:
        """Extract text from CSV file by converting rows to structured readable text."""
        try:
            df = pd.read_csv(file_path)
            rows = []
            headers = list(df.columns)
            for idx, row in df.iterrows():
                row_str = ", ".join([f"{col}: {val}" for col, val in zip(headers, row.values)])
                cleaned = self.clean_text(row_str)
                if cleaned:
                    rows.append((idx + 1, cleaned))
            return rows
        except Exception as e:
            print(f"Error parsing CSV {file_path}: {e}")
            return []

    def extract_text_from_image(self, file_path: str) -> List[Tuple[int, str]]:
        """Extract text from standalone image files (PNG, JPG, JPEG, WEBP) using Gemini OCR."""
        try:
            img = Image.open(file_path)
            ocr_text = self._ocr_page_image_with_gemini(img, 1)
            cleaned = self.clean_text(ocr_text)
            return [(1, cleaned)] if cleaned else []
        except Exception as e:
            print(f"Error extracting text from image {file_path}: {e}")
            return []

    def process_file(self, file_path: str, file_type: str) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Parses file based on file_type, cleans text, splits into chunks, and returns:
        (full_raw_text, list of chunk_dicts)
        """
        file_type = file_type.lower().strip('.')
        pages_content: List[Tuple[int, str]] = []

        if file_type == 'pdf':
            pages_content = self.extract_text_from_pdf(file_path)
        elif file_type == 'docx':
            pages_content = self.extract_text_from_docx(file_path)
        elif file_type in ['txt', 'md', 'json', 'log']:
            pages_content = self.extract_text_from_txt(file_path)
        elif file_type == 'csv':
            pages_content = self.extract_text_from_csv(file_path)
        elif file_type in ['png', 'jpg', 'jpeg', 'webp']:
            pages_content = self.extract_text_from_image(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_type}")

        full_raw_text = "\n\n".join([text for _, text in pages_content])
        
        splitter = self._get_splitter()
        chunks = []
        chunk_idx = 0

        for page_num, text in pages_content:
            sub_chunks = splitter.split_text(text)
            for sub_chunk in sub_chunks:
                if len(sub_chunk.strip()) > 10:  # Ignore tiny noise chunks
                    chunks.append({
                        "chunk_index": chunk_idx,
                        "page_number": page_num,
                        "content": sub_chunk,
                        "length": len(sub_chunk)
                    })
                    chunk_idx += 1

        return full_raw_text, chunks


doc_processor = DocumentProcessor()
