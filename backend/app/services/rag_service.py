import os
import json
from typing import List, Optional, Tuple, Dict
from sqlalchemy.orm import Session

# Disable ChromaDB telemetry before importing
os.environ['ANONYMIZED_TELEMETRY'] = 'False'

# Text splitting
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Chat model and embeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings

# Vector store
from langchain_chroma import Chroma

# Document class
from langchain_core.documents import Document

# LCEL primitives
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser

# PDF readers
import pdfplumber
from pypdf import PdfReader

# Word and PowerPoint readers
from docx import Document as DocxDocument
from pptx import Presentation

# Project settings
from ..config import settings


class RAGService:
    """Handles document ingestion and retrieval-augmented generation."""

    def __init__(self):
        # Lazy initialization - don't create objects until first use
        self._embeddings = None
        self._text_splitter = None
        self._initialized = False
    
    def _ensure_initialized(self):
        """Initialize expensive objects only when first needed."""
        if self._initialized:
            return
        
        # Use free local embeddings (no API required)
        self._embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        self._text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )
        os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)
        self._initialized = True
    
    @property
    def embeddings(self):
        self._ensure_initialized()
        return self._embeddings
    
    @property
    def text_splitter(self):
        self._ensure_initialized()
        return self._text_splitter

    def _get_collection_name(self, course_id: int) -> str:
        return f"course_{course_id}"

    def _get_vectorstore(self, course_id: int) -> Chroma:
        return Chroma(
            collection_name=self._get_collection_name(course_id),
            embedding_function=self.embeddings,
            persist_directory=settings.CHROMA_PERSIST_DIRECTORY,
        )

    # ── Document ingestion ──────────────────────────────────────────────────

    def extract_text_from_pdf(self, file_path: str) -> List[Tuple[str, int]]:
        """Extract text from PDF with page numbers. Returns list of (text, page_num)."""
        pages = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        pages.append((text, i + 1))
        except Exception:
            # Fallback to pypdf
            reader = PdfReader(file_path)
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append((text, i + 1))
        return pages

    def extract_text_from_txt(self, file_path: str) -> List[Tuple[str, int]]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return [(f.read(), 1)]
    
    def extract_text_from_docx(self, file_path: str) -> List[Tuple[str, int]]:
        """Extract text from Word document (.docx)."""
        try:
            doc = DocxDocument(file_path)
            text_parts = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            full_text = "\n".join(text_parts)
            return [(full_text, 1)] if full_text.strip() else []
        except Exception as e:
            print(f"Error extracting text from DOCX: {e}")
            return []
    
    def extract_text_from_pptx(self, file_path: str) -> List[Tuple[str, int]]:
        """Extract text from PowerPoint (.pptx). Returns list of (text, slide_num)."""
        try:
            prs = Presentation(file_path)
            slides_text = []
            for i, slide in enumerate(prs.slides, start=1):
                slide_text = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text)
                if slide_text:
                    slides_text.append(("\n".join(slide_text), i))
            return slides_text
        except Exception as e:
            print(f"Error extracting text from PPTX: {e}")
            return []

    def extract_text(self, file_path: str) -> List[Tuple[str, int]]:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            return self.extract_text_from_pdf(file_path)
        elif ext in (".txt", ".md"):
            return self.extract_text_from_txt(file_path)
        elif ext == ".docx":
            return self.extract_text_from_docx(file_path)
        elif ext == ".pptx":
            return self.extract_text_from_pptx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    def ingest_document(
        self,
        file_path: str,
        course_id: int,
        material_id: int,
        file_name: str,
    ) -> int:
        """
        Full RAG ingestion pipeline:
          Extract text → Chunk → Embed → Store in Chroma
        Returns number of chunks stored.
        """
        pages = self.extract_text(file_path)
        if not pages:
            raise ValueError("No text could be extracted from document.")

        documents: List[Document] = []
        for text, page_num in pages:
            chunks = self.text_splitter.split_text(text)
            for chunk in chunks:
                doc = Document(
                    page_content=chunk,
                    metadata={
                        "course_id": course_id,
                        "material_id": material_id,
                        "source": file_name,
                        "page": page_num,
                    },
                )
                documents.append(doc)

        vectorstore = self._get_vectorstore(course_id)
        vectorstore.add_documents(documents)
        return len(documents)

    # ── Query / Retrieval ───────────────────────────────────────────────────

    def similarity_search(
        self,
        query: str,
        course_id: int,
        top_k: Optional[int] = None,
    ) -> List[Document]:
        """Retrieve semantically similar chunks from the vector store."""
        top_k = top_k or settings.TOP_K_RESULTS
        vectorstore = self._get_vectorstore(course_id)
        return vectorstore.similarity_search(query, k=top_k)

    def query(
        self,
        question: str,
        course_id: int,
        chat_history: Optional[List[dict]] = None,
    ) -> dict:
        """
        Full RAG query pipeline:
          Embed query → Retrieve chunks → Build prompt → Generate LLM answer
        Returns {answer, sources}
        """
        chat_history = chat_history or []

        # Choose LLM based on configuration
        if settings.USE_OPENAI:
            llm = ChatOpenAI(
                model=settings.OPENAI_MODEL,
                temperature=0.3,
                api_key=settings.OPENAI_API_KEY,
            )
        elif settings.USE_OPENROUTER:
            llm = ChatOpenAI(
                model="google/gemini-2.0-flash-exp:free",
                temperature=0.3,
                openai_api_key=settings.OPENROUTER_API_KEY,
                openai_api_base="https://openrouter.ai/api/v1",
            )
        else:
            llm = ChatGoogleGenerativeAI(
                model=settings.GOOGLE_MODEL,
                temperature=0.3,
                google_api_key=settings.GOOGLE_API_KEY,
            )

        vectorstore = self._get_vectorstore(course_id)
        retriever = vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={
                "k": settings.TOP_K_RESULTS,
                "filter": {"type": "chunk"}  # Only retrieve document chunks, not Q&A questions
            },
        )

        # Convert chat history to message objects
        history_messages = []
        for msg in chat_history:
            if msg.get("role") == "user":
                history_messages.append(HumanMessage(content=msg.get("content", "")))
            elif msg.get("role") == "assistant":
                history_messages.append(AIMessage(content=msg.get("content", "")))

        # Build reliable context-first prompt to prevent hallucination
        prompt = ChatPromptTemplate.from_messages([
            ("system", (
                "You are a reliable educational AI assistant using a retrieval-augmented system.\n\n"
                "Your goal is to provide accurate, clear, and useful answers using the provided context, "
                "while avoiding hallucinations.\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "CORE RULES:\n\n"
                "1. CONTEXT-FIRST ANSWERING\n"
                "   • Use the provided context as the primary source\n"
                "   • Prefer information directly supported by the context\n\n"
                "2. HANDLING MISSING INFORMATION\n"
                "   • If the answer is NOT found in the context:\n"
                "     - Respond with: \"Answer not found in the provided material\"\n"
                "     - Do NOT generate or guess an answer\n"
                "     - Do NOT include any sources in this case\n\n"
                "3. COMPLETE BUT RELEVANT ANSWERS\n"
                "   • Provide a sufficiently detailed answer (not too short)\n"
                "   • Include all relevant points from the context\n"
                "   • Avoid unnecessary repetition\n\n"
                "4. REMOVE DUPLICATES\n"
                "   • Do NOT repeat the same information\n"
                "   • Do NOT repeat the same citation multiple times\n"
                "   • Ensure each source is listed only once\n\n"
                "5. CITATION RULES (STRICT)\n"
                "   • Include citations ONLY if the answer is found in the context\n"
                "   • Deduplicate citations (each source appears once)\n"
                "   • Mention document name, page, or section if available\n\n"
                "6. STRUCTURED OUTPUT\n"
                "   • If the topic allows, organize the answer into:\n"
                "     - Definition\n"
                "     - Explanation / Details\n"
                "   • Keep it clear and readable\n\n"
                "7. GENERAL KNOWLEDGE EDGE CASE\n"
                "   • If the question is clearly a basic general knowledge question\n"
                "     AND no relevant context is provided:\n"
                "     - Respond with: \"This information is not available in the uploaded study material\"\n"
                "     - Do NOT provide external knowledge\n"
                "     - Do NOT include citations\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "Context:\n{context}\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "OUTPUT FORMAT:\n\n"
                "Answer:\n"
                "[Clear, structured answer OR fallback message]\n\n"
                "Sources:\n"
                "[List of unique sources]  (Only if answer exists)"
            )),
            *[(msg.type, msg.content) for msg in history_messages],
            ("human", "{question}"),
        ])

        # Retrieve documents manually
        retrieved_docs = retriever.invoke(question)
        context = "\n\n".join(doc.page_content for doc in retrieved_docs)

        # LCEL chain: prompt | llm | parser
        chain = prompt | llm | StrOutputParser()
        answer = chain.invoke({"context": context, "question": question})

        # Only include sources if answer was found (not a fallback message)
        sources = []
        fallback_messages = [
            "Answer not found in the provided material",
            "This information is not available in the uploaded study material"
        ]
        
        # Check if answer contains fallback message
        is_fallback = any(fallback in answer for fallback in fallback_messages)
        
        if not is_fallback:
            # Deduplicate sources by source path
            seen_sources = set()
            for doc in retrieved_docs:
                source_path = doc.metadata.get("source", "Unknown")
                if source_path not in seen_sources:
                    seen_sources.add(source_path)
                    sources.append({
                        "content": doc.page_content[:300],
                        "source": source_path,
                        "page": doc.metadata.get("page"),
                    })

        return {
            "answer": answer,
            "sources": sources,
        }

    def delete_course_documents(self, course_id: int) -> None:
        """Remove all vectors for a given course from Chroma."""
        vectorstore = self._get_vectorstore(course_id)
        vectorstore.delete_collection()

    # ── Q&A Generation (New) ────────────────────────────────────────────────

    def generate_qa_from_chunk(
        self, 
        chunk_text: str, 
        source: str, 
        page: int,
        course_id: int
    ) -> List[Dict[str, str]]:
        """
        Generate 3-5 diverse Q&A pairs from a text chunk using LLM.
        Returns: [{"question": "...", "answer": "...", "type": "..."}, ...]
        """
        if not chunk_text or len(chunk_text.strip()) < 50:
            return []  # Skip very short chunks
        
        prompt = f"""You are an educational content generator. Based on the text below, generate 3-5 high-quality educational questions with their answers.

Create diverse questions covering:
1. Factual recall (What is...? Define...)
2. Conceptual understanding (Why...? How does...?)
3. Application (How would you...? What would happen if...?)
4. Analysis (Compare... What is the difference...?)

Text:
{chunk_text}

Return ONLY a valid JSON array in this exact format (no additional text):
[
  {{"question": "What is...", "answer": "The answer is...", "type": "factual"}},
  {{"question": "Why does...", "answer": "Because...", "type": "conceptual"}},
  {{"question": "How would you...", "answer": "You would...", "type": "application"}}
]"""

        try:
            # Choose LLM based on configuration
            if settings.USE_OPENROUTER:
                llm = ChatOpenAI(
                    model="google/gemini-2.0-flash-exp:free",
                    temperature=0.7,
                    openai_api_key=settings.OPENROUTER_API_KEY,
                    openai_api_base="https://openrouter.ai/api/v1",
                )
            else:
                llm = ChatGoogleGenerativeAI(
                    model=settings.GOOGLE_MODEL,
                    temperature=0.7,
                    google_api_key=settings.GOOGLE_API_KEY,
                )
            
            response = llm.invoke(prompt)
            content = response.content.strip()
            
            # Try to parse JSON
            # Sometimes LLM wraps in markdown code blocks
            if content.startswith("```"):
                # Extract JSON from code block
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            qa_pairs = json.loads(content)
            
            # Validate format
            if not isinstance(qa_pairs, list):
                print(f"[QA Gen] Invalid format for {source} page {page}")
                return []
            
            # Filter and validate each Q&A pair
            valid_pairs = []
            for qa in qa_pairs:
                if (isinstance(qa, dict) and 
                    "question" in qa and 
                    "answer" in qa and
                    len(qa["question"].strip()) > 10 and
                    len(qa["answer"].strip()) > 10):
                    
                    qa.setdefault("type", "general")
                    valid_pairs.append(qa)
            
            print(f"[QA Gen] Generated {len(valid_pairs)} Q&A pairs from {source} page {page}")
            return valid_pairs
            
        except json.JSONDecodeError as e:
            print(f"[QA Gen] JSON parse error for {source} page {page}: {e}")
            return []
        except Exception as e:
            print(f"[QA Gen] Error generating Q&A for {source} page {page}: {e}")
            return []

    def ingest_document_with_qa(
        self,
        file_path: str,
        course_id: int,
        material_id: int,
        file_name: str,
    ) -> Dict[str, int]:
        """
        Enhanced ingestion: Extract text → Chunk → Generate Q&A pairs → Store
        Returns: {"chunks": N, "qa_pairs": M}
        """
        from ..database.connection import SessionLocal
        from ..models.qa import GeneratedQA
        
        pages = self.extract_text(file_path)
        if not pages:
            raise ValueError("No text could be extracted from document.")

        db = SessionLocal()
        total_chunks = 0
        total_qa_pairs = 0
        
        try:
            # Prepare documents for vector store
            question_documents = []
            chunk_documents = []
            
            for text, page_num in pages:
                chunks = self.text_splitter.split_text(text)
                
                for chunk_idx, chunk in enumerate(chunks):
                    total_chunks += 1
                    
                    # Store original chunk for RAG (important!)
                    chunk_doc = Document(
                        page_content=chunk,
                        metadata={
                            "course_id": course_id,
                            "material_id": material_id,
                            "source": file_name,
                            "page": page_num,
                            "type": "chunk"
                        }
                    )
                    chunk_documents.append(chunk_doc)
                    
                    # Generate Q&A pairs from this chunk
                    qa_pairs = self.generate_qa_from_chunk(
                        chunk_text=chunk,
                        source=file_name,
                        page=page_num,
                        course_id=course_id
                    )
                    
                    for qa in qa_pairs:
                        # Store Q&A in database
                        qa_record = GeneratedQA(
                            course_id=course_id,
                            material_id=material_id,
                            chunk_text=chunk,
                            question=qa["question"],
                            answer=qa["answer"],
                            source=file_name,
                            page=page_num,
                            question_type=qa.get("type", "general"),
                            confidence_score=1.0
                        )
                        db.add(qa_record)
                        db.flush()  # Get the ID
                        
                        # Prepare question for vector store
                        question_doc = Document(
                            page_content=qa["question"],
                            metadata={
                                "qa_id": qa_record.id,
                                "course_id": course_id,
                                "material_id": material_id,
                                "source": file_name,
                                "page": page_num,
                                "type": "qa"
                            }
                        )
                        question_documents.append(question_doc)
                        total_qa_pairs += 1
            
            db.commit()
            
            # Store both chunks and questions in vector store
            vectorstore = self._get_vectorstore(course_id)
            if chunk_documents:
                vectorstore.add_documents(chunk_documents)
                print(f"[RAG] Added {len(chunk_documents)} document chunks to vector store")
            if question_documents:
                vectorstore.add_documents(question_documents)
                print(f"[RAG] Added {len(question_documents)} Q&A questions to vector store")
            
            print(f"[RAG] Indexed {total_chunks} chunks, generated {total_qa_pairs} Q&A pairs")
            return {"chunks": total_chunks, "qa_pairs": total_qa_pairs}
            
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()

    # ── Hybrid Query System ─────────────────────────────────────────────────

    def query_hybrid(
        self,
        question: str,
        course_id: int,
        chat_history: Optional[List[dict]] = None,
        similarity_threshold: float = 0.75
    ) -> dict:
        """
        Hybrid query approach:
        1. Try to find matching pre-generated Q&A (fast)
        2. If no good match, fall back to dynamic RAG (flexible)
        """
        from ..database.connection import SessionLocal
        from ..models.qa import GeneratedQA
        
        # Step 1: Try pre-generated Q&A
        try:
            vectorstore = self._get_vectorstore(course_id)
            
            # Search for similar questions
            similar_questions = vectorstore.similarity_search_with_score(
                question, 
                k=3
            )
            
            if similar_questions and len(similar_questions) > 0:
                best_match, score = similar_questions[0]
                
                # Score is actually distance (lower is better in Chroma)
                # Convert to similarity (higher is better)
                similarity = 1 - min(score, 1.0)
                
                print(f"[Hybrid Query] Best match similarity: {similarity:.2f}")
                
                # If similarity is high enough, use pre-generated answer
                if similarity >= similarity_threshold:
                    qa_id = best_match.metadata.get("qa_id")
                    
                    if qa_id:
                        db = SessionLocal()
                        try:
                            qa_record = db.query(GeneratedQA).filter(
                                GeneratedQA.id == qa_id
                            ).first()
                            
                            if qa_record:
                                print(f"[Hybrid Query] Using pre-generated answer (Q&A ID: {qa_id})")
                                return {
                                    "answer": qa_record.answer,
                                    "sources": [{
                                        "content": qa_record.chunk_text[:300],
                                        "source": qa_record.source,
                                        "page": qa_record.page
                                    }],
                                    "method": "pre-generated",
                                    "matched_question": qa_record.question
                                }
                        finally:
                            db.close()
        
        except Exception as e:
            print(f"[Hybrid Query] Pre-generated search failed: {e}")
        
        # Step 2: Fall back to dynamic RAG
        print("[Hybrid Query] Falling back to dynamic RAG")
        result = self.query(question, course_id, chat_history)
        result["method"] = "dynamic"
        return result


# Singleton instance
rag_service = RAGService()