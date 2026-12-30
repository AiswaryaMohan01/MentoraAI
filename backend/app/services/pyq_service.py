"""Service for processing Previous Year Question Papers (PYQs)"""
import os
import hashlib
import logging
from typing import List, Dict, Tuple, Optional
from pathlib import Path
from datetime import datetime

import pytesseract
from PIL import Image
from PyPDF2 import PdfReader
from docx import Document as DocxDocument
from pptx import Presentation
import google.generativeai as genai
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

from ..models.pyq import PYQDocument, ExtractedQuestion, QuestionCluster
from ..models.user import User
from ..database.connection import SessionLocal
from ..config import settings

# Configure Gemini
genai.configure(api_key=settings.GEMINI_API_KEY)

# Configure Poppler path for pdf2image
POPPLER_PATH = r"C:\Users\aiswa\poppler\poppler-24.08.0\Library\bin"

# Configure Tesseract OCR path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

logger = logging.getLogger(__name__)


class PYQService:
    """Service for processing and analyzing PYQ documents"""

    def __init__(self):
        self.upload_dir = Path("uploads/pyqs")
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Lazy-load embedding model to avoid network errors during startup
        self._embedding_model = None

    @property
    def embedding_model(self):
        """Lazy-load embedding model on first use"""
        if self._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            except Exception as e:
                logger.warning(f"Failed to load embedding model: {e}. PYQ clustering disabled.")
                self._embedding_model = None
        return self._embedding_model

    def calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file for duplicate detection"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file - handles both text and image-based PDFs"""
        try:
            import pdfplumber
            text = ""
            
            # Try pdfplumber first (best for text-based PDFs)
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            # If minimal text extracted, PDF might be image-based - use OCR
            if len(text.strip()) < 100:
                logger.info("PDF appears to be image-based, attempting OCR...")
                try:
                    from pdf2image import convert_from_path
                    from PIL import Image
                    import pytesseract
                    
                    # Convert PDF pages to images with explicit poppler path
                    images = convert_from_path(file_path, poppler_path=POPPLER_PATH)
                    text = ""
                    
                    for i, image in enumerate(images):
                        logger.info(f"Processing page {i+1}/{len(images)} with OCR...")
                        page_text = pytesseract.image_to_string(image)
                        text += page_text + "\n"
                    
                    logger.info(f"OCR completed - extracted {len(text)} characters")
                    
                except ImportError:
                    logger.error("pdf2image not installed. Install with: pip install pdf2image")
                    logger.info("Falling back to PyPDF2...")
                    reader = PdfReader(file_path)
                    text = ""
                    for page in reader.pages:
                        text += page.extract_text() + "\n"
                except Exception as ocr_error:
                    logger.error(f"OCR failed: {ocr_error}")
                    logger.info("Falling back to PyPDF2...")
                    reader = PdfReader(file_path)
                    text = ""
                    for page in reader.pages:
                        text += page.extract_text() + "\n"
            
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            return ""

    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from Word document"""
        try:
            doc = DocxDocument(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {e}")
            return ""

    def extract_text_from_pptx(self, file_path: str) -> str:
        """Extract text from PowerPoint presentation"""
        try:
            prs = Presentation(file_path)
            text = ""
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from PPTX: {e}")
            return ""

    def extract_text_from_image(self, file_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from image: {e}")
            return ""

    def extract_text(self, file_path: str, file_type: str) -> str:
        """Extract text from file based on type"""
        file_type = file_type.lower()
        
        if file_type == "pdf":
            return self.extract_text_from_pdf(file_path)
        elif file_type in ["doc", "docx"]:
            return self.extract_text_from_docx(file_path)
        elif file_type in ["ppt", "pptx"]:
            return self.extract_text_from_pptx(file_path)
        elif file_type in ["jpg", "jpeg", "png"]:
            return self.extract_text_from_image(file_path)
        else:
            logger.error(f"Unsupported file type: {file_type}")
            return ""

    def extract_questions_with_llm(self, text: str) -> List[Dict[str, str]]:
        """Extract questions from text using Gemini LLM"""
        if not text or len(text.strip()) < 50:
            return []

        prompt = f"""You are an expert at analyzing exam papers and extracting questions.

Extract ALL questions from the following exam paper text. Include:
- Multiple choice questions (MCQs)
- Short answer questions
- Long answer/essay questions
- True/False questions
- Fill in the blanks
- Any other question formats

For each question, identify its type and return it in this EXACT JSON format:
[
  {{"question": "Full question text here?", "type": "MCQ"}},
  {{"question": "Another question?", "type": "Short Answer"}},
  ...
]

Rules:
1. Extract the COMPLETE question text including all options for MCQs
2. Do NOT include answers, explanations, or marking schemes
3. Clean up formatting but preserve the question meaning
4. Return ONLY valid JSON array, no other text
5. If no questions found, return empty array []

Text from exam paper:
{text[:8000]}

JSON output:"""

        try:
            model = genai.GenerativeModel('gemini-2.5-flash')
            response = model.generate_content(prompt)
            
            # Parse JSON response
            import json
            result_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if result_text.startswith("```json"):
                result_text = result_text.replace("```json", "").replace("```", "").strip()
            elif result_text.startswith("```"):
                result_text = result_text.replace("```", "").strip()
            
            questions = json.loads(result_text)
            return questions if isinstance(questions, list) else []
            
        except Exception as e:
            logger.error(f"Error extracting questions with LLM: {e}")
            return []

    def generate_representative_question(
        self, 
        questions: List[str],
        db: SessionLocal
    ) -> str:
        """
        Use LLM to generate a clean, representative question from similar variants
        """
        if len(questions) == 1:
            return questions[0]
        
        try:
            # Create prompt for LLM to merge similar questions
            prompt = f"""You are given multiple variations of the same exam question from different years.
Create ONE clean, comprehensive question that best represents all variations.

Question variations:
{chr(10).join(f'{i+1}. {q}' for i, q in enumerate(questions))}

Return ONLY the final merged question text, nothing else."""

            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(prompt)
            
            merged_question = response.text.strip()
            return merged_question if merged_question else questions[0]
            
        except Exception as e:
            logger.error(f"Error generating representative question: {e}")
            # Fallback to longest question
            return max(questions, key=len)

    def cluster_similar_questions_advanced(
        self,
        questions: List[ExtractedQuestion],
        similarity_threshold: float = 0.85
    ) -> Dict[int, List[ExtractedQuestion]]:
        """
        Advanced clustering using embeddings + cosine similarity
        Groups semantically similar questions together
        Returns: Dict[cluster_index, List[questions]]
        """
        if not questions:
            return {}
        
        # Generate embeddings for all questions
        question_texts = [q.question_text for q in questions]
        embeddings = self.embedding_model.encode(question_texts)
        
        # Calculate pairwise cosine similarities
        similarity_matrix = cosine_similarity(embeddings)
        
        # Simple threshold-based clustering
        n = len(questions)
        assigned = set()
        clusters = {}
        cluster_idx = 0
        
        for i in range(n):
            if i in assigned:
                continue
            
            # Start new cluster
            cluster = [questions[i]]
            assigned.add(i)
            
            # Find all similar questions
            for j in range(i + 1, n):
                if j in assigned:
                    continue
                
                if similarity_matrix[i][j] >= similarity_threshold:
                    cluster.append(questions[j])
                    assigned.add(j)
            
            clusters[cluster_idx] = cluster
            cluster_idx += 1
        
        return clusters

    def process_document(self, pyq_doc: PYQDocument, db: SessionLocal) -> Tuple[bool, str]:
        """
        Process a PYQ document: extract text, extract questions, cluster similar questions
        Returns (success: bool, message: str)
        """
        try:
            # Update status
            pyq_doc.processing_status = "processing"
            db.commit()

            # Extract text
            logger.info(f"Extracting text from {pyq_doc.file_name}...")
            text = self.extract_text(pyq_doc.file_path, pyq_doc.file_type)
            
            if not text:
                pyq_doc.processing_status = "failed"
                pyq_doc.error_message = "Could not extract text from document"
                db.commit()
                return False, "Could not extract text from document"

            # Extract questions using LLM
            logger.info(f"Extracting questions from {pyq_doc.file_name}...")
            questions_data = self.extract_questions_with_llm(text)
            
            if not questions_data:
                pyq_doc.processing_status = "failed"
                pyq_doc.error_message = "No questions found in document"
                db.commit()
                return False, "No questions found in document"

            # Save extracted questions (no hash-based deduplication)
            extracted_questions = []
            for q_data in questions_data:
                question_text = q_data.get("question", "")
                question_type = q_data.get("type", "Unknown")
                
                if not question_text:
                    continue

                # Create new extracted question (semantic dedup happens in clustering)
                ext_question = ExtractedQuestion(
                    course_id=pyq_doc.course_id,
                    document_id=pyq_doc.id,
                    question_text=question_text,
                    question_type=question_type
                )
                db.add(ext_question)
                extracted_questions.append(ext_question)

            db.commit()

            # Refresh to get IDs
            for eq in extracted_questions:
                db.refresh(eq)

            logger.info(f"Saved {len(extracted_questions)} questions, now clustering...")

            # Get ALL questions for this course (including newly added ones)
            all_course_questions = db.query(ExtractedQuestion).filter(
                ExtractedQuestion.course_id == pyq_doc.course_id
            ).all()

            # Perform semantic clustering on all questions
            semantic_clusters = self.cluster_similar_questions_advanced(
                all_course_questions,
                similarity_threshold=0.85
            )

            logger.info(f"Found {len(semantic_clusters)} semantic clusters")

            # Clear existing clusters and recreate based on new semantic analysis
            # This ensures clusters are always up-to-date with latest semantic grouping
            existing_clusters = db.query(QuestionCluster).filter(
                QuestionCluster.course_id == pyq_doc.course_id
            ).all()
            
            for cluster in existing_clusters:
                db.delete(cluster)
            db.commit()

            # Create new clusters from semantic analysis
            for cluster_idx, questions_in_cluster in semantic_clusters.items():
                # Get all question texts for LLM merging
                question_texts = [q.question_text for q in questions_in_cluster]
                
                # Use LLM to generate representative question
                representative_q = self.generate_representative_question(question_texts, db)
                
                # Get unique document IDs for this cluster
                doc_ids = list(set(q.document_id for q in questions_in_cluster))
                
                # Create cluster
                new_cluster = QuestionCluster(
                    course_id=pyq_doc.course_id,
                    representative_question=representative_q,
                    total_occurrences=len(questions_in_cluster),  # Count all question occurrences in cluster
                    source_doc_ids=doc_ids
                )
                db.add(new_cluster)
                db.commit()
                db.refresh(new_cluster)
                
                # Assign all questions in this cluster
                for question in questions_in_cluster:
                    question.cluster_id = new_cluster.id
            
            db.commit()

            
            db.commit()

            # Update importance scores based on frequency
            self._update_importance_scores(pyq_doc.course_id, db)

            # Mark as completed
            pyq_doc.processing_status = "completed"
            pyq_doc.is_processed = True
            db.commit()

            logger.info(f"✅ Successfully processed {pyq_doc.file_name}: {len(extracted_questions)} questions extracted into {len(semantic_clusters)} semantic clusters")
            return True, f"Successfully extracted {len(extracted_questions)} questions"

        except Exception as e:
            logger.error(f"Error processing document: {e}")
            pyq_doc.processing_status = "failed"
            pyq_doc.error_message = str(e)
            db.commit()
            return False, str(e)

    def _update_importance_scores(self, course_id: int, db: SessionLocal):
        """Update importance scores for all clusters in a course"""
        clusters = db.query(QuestionCluster).filter(
            QuestionCluster.course_id == course_id
        ).all()

        if not clusters:
            return

        # Get total number of processed documents for this course
        total_docs = db.query(PYQDocument).filter(
            PYQDocument.course_id == course_id,
            PYQDocument.is_processed == True
        ).count()
        
        if total_docs == 0:
            return
        
        for cluster in clusters:
            # New formula: (Occurrences / Total Documents) × 100
            cluster.importance_score = (cluster.total_occurrences / total_docs) * 100

        db.commit()
