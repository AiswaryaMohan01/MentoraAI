"""
ADVANCED HYBRID RAG SYSTEM
Production-ready implementation with:
- Query understanding
- Hybrid retrieval (keyword + vector)
- Re-ranking
- Smart context building
- Anti-hallucination safeguards
- Caching
- Graceful fallbacks
"""

import os
import json
import hashlib
import re
from typing import List, Optional, Tuple, Dict, Any
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, and_

# Disable ChromaDB telemetry
os.environ['ANONYMIZED_TELEMETRY'] = 'False'

# Text splitting
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Chat model and embeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings

# Document class
from langchain_core.documents import Document

# LCEL primitives
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser

# FAISS for vector search
import numpy as np
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    print("[HYBRID RAG] FAISS not available - will use vector-only fallback")
    FAISS_AVAILABLE = False

# PDF readers (from existing service)
import pdfplumber
from pypdf import PdfReader
from docx import Document as DocxDocument
from pptx import Presentation

# Project imports
from ..config import settings
from ..models.document_chunk import DocumentChunk
from ..models.query_cache import QueryCache


class QueryUnderstanding:
    """
    Step 1: Classify and understand user queries
    """
    
    @staticmethod
    def classify_query(query: str) -> str:
        """
        Classify query type using rule-based approach.
        Returns: definition, explanation, comparison, list, benefits, pyq, general
        """
        query_lower = query.lower().strip()
        
        # Definition patterns
        if any(pattern in query_lower for pattern in [
            "what is", "what are", "define", "definition of", "meaning of"
        ]):
            return "definition"
        
        # Benefits/Advantages patterns (NEW)
        if any(pattern in query_lower for pattern in [
            "benefit", "advantage", "importance", "why use",
            "why is it important", "pros of", "merits of"
        ]):
            return "benefits"
        
        # Comparison patterns
        if any(pattern in query_lower for pattern in [
            "difference between", "compare", "versus", "vs", 
            "differentiate", "contrast"
        ]):
            return "comparison"
        
        # List patterns
        if any(pattern in query_lower for pattern in [
            "list", "types of", "kinds of", "categories of",
            "enumerate", "name the"
        ]):
            return "list"
        
        # Explanation patterns
        if any(pattern in query_lower for pattern in [
            "explain", "how does", "how to", "why", "describe",
            "elaborate", "discuss"
        ]):
            return "explanation"
        
        # PYQ patterns
        if any(pattern in query_lower for pattern in [
            "previous year", "pyq", "exam question", "past paper"
        ]):
            return "pyq"
        
        return "general"
    
    @staticmethod
    def expand_query(query: str) -> List[str]:
        """
        Generate query variations for better recall.
        Returns: [original_query, variation1, variation2]
        """
        query_lower = query.lower().strip()
        variations = [query]
        
        # Synonym expansion
        synonyms = {
            "benefit": ["advantage", "importance", "significance"],
            "problem": ["issue", "challenge", "difficulty"],
            "method": ["technique", "approach", "way"],
            "use": ["application", "purpose", "utility"],
            "feature": ["characteristic", "property", "attribute"],
        }
        
        for word, syns in synonyms.items():
            if word in query_lower:
                for syn in syns[:2]:  # Limit to 2 synonyms
                    variation = query_lower.replace(word, syn)
                    if variation not in variations:
                        variations.append(variation)
        
        return variations[:3]  # Return max 3 variations


class HybridRetriever:
    """
    Step 2 & 3: Perform hybrid retrieval using both keyword and vector search
    """
    
    def __init__(self, embeddings):
        self.embeddings = embeddings
        self.faiss_indexes = {}  # course_id -> FAISS index
        self.id_mappings = {}    # course_id -> list of chunk IDs
    
    def keyword_search(
        self, 
        db: Session, 
        query: str, 
        course_id: int, 
        top_k: int = 5
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        PostgreSQL full-text search using to_tsvector.
        Returns: [(chunk, score), ...]
        """
        try:
            # Use PostgreSQL full-text search
            sql = text("""
                SELECT id, course_id, material_id, content, page_number, 
                       source, chunk_index, faiss_index,
                       ts_rank(to_tsvector('english', content), plainto_tsquery('english', :query)) as rank
                FROM document_chunks
                WHERE course_id = :course_id
                  AND to_tsvector('english', content) @@ plainto_tsquery('english', :query)
                ORDER BY rank DESC
                LIMIT :limit
            """)
            
            result = db.execute(
                sql,
                {"query": query, "course_id": course_id, "limit": top_k}
            )
            
            chunks_with_scores = []
            for row in result:
                chunk = DocumentChunk(
                    id=row.id,
                    course_id=row.course_id,
                    material_id=row.material_id,
                    content=row.content,
                    page_number=row.page_number,
                    source=row.source,
                    chunk_index=row.chunk_index,
                    faiss_index=row.faiss_index
                )
                score = float(row.rank) if row.rank else 0.0
                chunks_with_scores.append((chunk, score))
            
            print(f"[KEYWORD] Found {len(chunks_with_scores)} results")
            return chunks_with_scores
            
        except Exception as e:
            print(f"[KEYWORD] Search failed: {e}")
            return []
    
    def vector_search(
        self,
        db: Session,
        query: str,
        course_id: int,
        top_k: int = 5
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        FAISS vector similarity search.
        Returns: [(chunk, similarity_score), ...]
        """
        try:
            if not FAISS_AVAILABLE:
                print("[VECTOR] FAISS not available")
                return []
            
            # Get or build FAISS index for course
            if course_id not in self.faiss_indexes:
                self._build_faiss_index(db, course_id)
            
            if course_id not in self.faiss_indexes:
                print(f"[VECTOR] No index for course {course_id}")
                return []
            
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            query_vector = np.array([query_embedding], dtype=np.float32)
            
            # Search FAISS index
            index = self.faiss_indexes[course_id]
            distances, indices = index.search(query_vector, top_k)
            
            # Map back to chunks
            chunk_ids = self.id_mappings.get(course_id, [])
            results = []
            
            for idx, distance in zip(indices[0], distances[0]):
                if idx < len(chunk_ids):
                    chunk_id = chunk_ids[idx]
                    chunk = db.query(DocumentChunk).filter(
                        DocumentChunk.id == chunk_id
                    ).first()
                    
                    if chunk:
                        # Convert distance to similarity (0-1)
                        similarity = 1.0 / (1.0 + distance)
                        results.append((chunk, similarity))
            
            print(f"[VECTOR] Found {len(results)} results")
            return results
            
        except Exception as e:
            print(f"[VECTOR] Search failed: {e}")
            return []
    
    def _build_faiss_index(self, db: Session, course_id: int):
        """Build FAISS index for a course"""
        try:
            # Get all chunks for course
            chunks = db.query(DocumentChunk).filter(
                DocumentChunk.course_id == course_id
            ).all()
            
            if not chunks:
                print(f"[FAISS] No chunks for course {course_id}")
                return
            
            # Generate embeddings in batch
            texts = [chunk.content for chunk in chunks]
            embeddings = self.embeddings.embed_documents(texts)
            
            # Create FAISS index
            dimension = len(embeddings[0])
            index = faiss.IndexFlatL2(dimension)
            
            # Add vectors
            vectors = np.array(embeddings, dtype=np.float32)
            index.add(vectors)
            
            # Store
            self.faiss_indexes[course_id] = index
            self.id_mappings[course_id] = [chunk.id for chunk in chunks]
            
            print(f"[FAISS] Built index for course {course_id}: {len(chunks)} chunks")
            
        except Exception as e:
            print(f"[FAISS] Index build failed: {e}")
    
    def hybrid_search(
        self,
        db: Session,
        query: str,
        course_id: int,
        top_k: int = 5,
        keyword_weight: float = 0.3,
        vector_weight: float = 0.7
    ) -> List[Tuple[DocumentChunk, float, str]]:
        """
        Combine keyword and vector search with re-ranking.
        Returns: [(chunk, combined_score, method), ...]
        """
        # Perform both searches
        keyword_results = self.keyword_search(db, query, course_id, top_k=top_k)
        vector_results = self.vector_search(db, query, course_id, top_k=top_k)
        
        # Combine results with scoring
        combined = {}
        
        # Add keyword results
        for chunk, score in keyword_results:
            combined[chunk.id] = {
                'chunk': chunk,
                'keyword_score': score,
                'vector_score': 0.0,
                'method': 'keyword'
            }
        
        # Add/update with vector results
        for chunk, score in vector_results:
            if chunk.id in combined:
                combined[chunk.id]['vector_score'] = score
                combined[chunk.id]['method'] = 'hybrid'
            else:
                combined[chunk.id] = {
                    'chunk': chunk,
                    'keyword_score': 0.0,
                    'vector_score': score,
                    'method': 'vector'
                }
        
        # Calculate combined scores
        ranked_results = []
        for chunk_id, data in combined.items():
            final_score = (
                keyword_weight * data['keyword_score'] +
                vector_weight * data['vector_score']
            )
            ranked_results.append((
                data['chunk'],
                final_score,
                data['method']
            ))
        
        # Sort by score
        ranked_results.sort(key=lambda x: x[1], reverse=True)
        
        # Return top_k
        final = ranked_results[:top_k]
        print(f"[HYBRID] Combined {len(keyword_results)} keyword + {len(vector_results)} vector → {len(final)} results")
        
        return final


class SmartContextBuilder:
    """
    Step 5 & 6: Build context intelligently based on query type
    """
    
    @staticmethod
    def deduplicate_chunks(
        chunks: List[Tuple[DocumentChunk, float, str]]
    ) -> List[Tuple[DocumentChunk, float, str]]:
        """
        Remove duplicate chunks based on content similarity.
        """
        seen_hashes = set()
        deduplicated = []
        
        for chunk, score, method in chunks:
            # Use first 100 chars as dedup key
            content_hash = hashlib.md5(
                chunk.content[:100].encode()
            ).hexdigest()
            
            if content_hash not in seen_hashes:
                seen_hashes.add(content_hash)
                deduplicated.append((chunk, score, method))
        
        print(f"[DEDUP] {len(chunks)} → {len(deduplicated)} chunks")
        return deduplicated
    
    @staticmethod
    def build_context(
        chunks: List[Tuple[DocumentChunk, float, str]],
        query_type: str,
        max_chunks: int = 5,
        max_chars: int = 3000
    ) -> Dict[str, Any]:
        """
        Build context based on query type.
        Returns: {context: str, sources: List[dict], metadata: dict}
        """
        # Adjust chunk count by query type
        if query_type == "definition":
            selected_chunks = chunks[:2]  # Top 2 for definitions
        elif query_type == "comparison":
            selected_chunks = chunks[:4]  # More for comparisons
        elif query_type == "list":
            selected_chunks = chunks[:3]
        else:
            selected_chunks = chunks[:max_chunks]
        
        # Build context string
        context_parts = []
        total_chars = 0
        sources = []
        seen_sources = set()
        
        for chunk, score, method in selected_chunks:
            # Limit total context size
            if total_chars + len(chunk.content) > max_chars:
                break
            
            context_parts.append(f"[Source: {chunk.source}, Page: {chunk.page_number}]\n{chunk.content}")
            total_chars += len(chunk.content)
            
            # Track unique sources
            source_key = f"{chunk.source}_{chunk.page_number}"
            if source_key not in seen_sources:
                seen_sources.add(source_key)
                sources.append({
                    "content": chunk.content[:300],
                    "source": chunk.source,
                    "page": chunk.page_number,
                    "score": score,
                    "method": method
                })
        
        context = "\n\n".join(context_parts)
        
        return {
            "context": context,
            "sources": sources,
            "metadata": {
                "total_chunks": len(selected_chunks),
                "total_chars": total_chars,
                "query_type": query_type
            }
        }


class PromptBuilder:
    """
    Step 7 & 8: Build structured prompts based on query type
    """
    
    @staticmethod
    def build_prompt(query: str, context: str, query_type: str) -> str:
        """
        Build type-specific prompt for better answers.
        """
        # COMPREHENSIVE RAG GUIDELINES
        base_rules = """You are a RAG-based educational AI assistant.

STRICT RULES:

1. Use the retrieved context as the PRIMARY source of truth.
2. If the answer is partially available:
   - You are ALLOWED to explain, expand, or rephrase using your knowledge
   - BUT you MUST stay consistent with the context
3. If the context contains the concept but not examples/benefits:
   - You MUST generate a clear explanation or example based on the concept
4. If the concept is completely missing:
   - Return: "Answer not found in the provided material"

ANSWER STYLE RULES:
- Always explain in simple terms
- Add examples when needed
- Add bullet points for benefits/differences
- Minimum 120 words if context exists

ANTI-HALLUCINATION:
- Do NOT introduce unrelated concepts
- Do NOT fabricate facts outside the topic
- Stay strictly within the domain of the retrieved content

CITATION RULES:
- Only cite sources if actual content is used
- Do NOT repeat same citation multiple times
- Do NOT cite if answer is generated without direct support"""

        # DYNAMIC FORMAT INSTRUCTIONS BASED ON QUERY TYPE
        if query_type == "definition":
            format_instructions = """
DEFINITION MODE:
Structure your answer as:
1. Definition: Clear, concise definition from context
2. Key Points: 2-3 important characteristics (explain if needed)
3. Example: Provide a practical example (generate if not in context, but must be relevant)

Minimum 120 words. Keep it focused and easy to understand."""

        elif query_type == "benefits":
            format_instructions = """
BENEFITS/ADVANTAGES MODE:
Structure your answer as bullet points:

Benefits/Advantages:
• Benefit 1: Clear explanation of the benefit
• Benefit 2: Clear explanation of the benefit
• Benefit 3: Clear explanation of the benefit
...

For each benefit:
- Explain WHY it's a benefit
- Provide a brief example or use case if relevant

Minimum 120 words total. Make it practical and easy to understand."""

        elif query_type == "comparison":
            format_instructions = """
COMPARISON MODE:
Structure your answer as a comparison:

| Feature | Item A | Item B |
|---------|--------|--------|
| ...     | ...    | ...    |

Then provide:
- Summary of key differences
- When to use each (if applicable)

Explain differences clearly with examples. Minimum 150 words."""

        elif query_type == "list":
            format_instructions = """
LIST MODE:
Structure your answer as:
1. Item 1: Brief explanation with context
2. Item 2: Brief explanation with context
3. Item 3: Brief explanation with context
...

For each item:
- Explain what it means
- Why it's important (if applicable)

Number all items clearly. Minimum 120 words total."""

        elif query_type == "explanation":
            format_instructions = """
EXPLANATION MODE:
Structure your answer as:
1. Overview: Brief introduction to the concept
2. Detailed Explanation: Break down the concept step-by-step or part-by-part
3. Example: Provide a practical example to illustrate (generate if not in context)
4. Key Takeaway: Summary of the most important point

Make it clear, comprehensive, and easy to understand. Minimum 150 words."""

        else:  # general
            format_instructions = """
GENERAL MODE:
Provide a clear, well-structured answer:
- Start with a brief overview
- Explain the key concepts
- Add examples if helpful
- Conclude with a summary or key point

Use paragraphs and formatting for readability. Minimum 120 words."""

        # ENHANCED PROMPT WITH SAFETY CHECKS
        prompt = f"""{base_rules}

Context:
{context}

{format_instructions}

Question: {query}

REMEMBER:
- If context is empty or irrelevant → "Answer not found in the provided material"
- If context has the concept → Explain clearly with examples
- If user asks for "benefits" or "advantages" → Use bullet points
- If user asks "difference" or "compare" → Use comparison structure
- Stay consistent with context, but explain thoroughly

Answer:"""

        return prompt


class CacheManager:
    """
    Step 11: Manage query caching for performance
    """
    
    @staticmethod
    def get_query_hash(query: str, course_id: int) -> str:
        """Generate unique hash for query+course"""
        content = f"{course_id}:{query.lower().strip()}"
        return hashlib.sha256(content.encode()).hexdigest()
    
    @staticmethod
    def get_cached_answer(
        db: Session,
        query: str,
        course_id: int,
        max_age_hours: int = 24
    ) -> Optional[Dict]:
        """
        Retrieve cached answer if available and fresh.
        Returns: {answer: str, sources: list} or None
        """
        try:
            query_hash = CacheManager.get_query_hash(query, course_id)
            
            # Check cache
            cache_entry = db.query(QueryCache).filter(
                and_(
                    QueryCache.query_hash == query_hash,
                    QueryCache.course_id == course_id
                )
            ).first()
            
            if not cache_entry:
                return None
            
            # Check freshness
            age = datetime.utcnow() - cache_entry.last_accessed
            if age.total_seconds() > (max_age_hours * 3600):
                print(f"[CACHE] Expired entry for: {query[:50]}")
                return None
            
            # Update hit count
            cache_entry.hit_count += 1
            cache_entry.last_accessed = datetime.utcnow()
            db.commit()
            
            print(f"[CACHE] HIT for: {query[:50]} (hits: {cache_entry.hit_count})")
            
            return {
                "answer": cache_entry.answer,
                "sources": cache_entry.sources,
                "cached": True
            }
            
        except Exception as e:
            print(f"[CACHE] Retrieval failed: {e}")
            return None
    
    @staticmethod
    def cache_answer(
        db: Session,
        query: str,
        course_id: int,
        query_type: str,
        answer: str,
        sources: List[Dict],
        retrieved_chunks: List[int] = None
    ):
        """Store answer in cache"""
        try:
            query_hash = CacheManager.get_query_hash(query, course_id)
            
            # Check if exists
            cache_entry = db.query(QueryCache).filter(
                QueryCache.query_hash == query_hash
            ).first()
            
            if cache_entry:
                # Update existing
                cache_entry.answer = answer
                cache_entry.sources = sources
                cache_entry.query_type = query_type
                cache_entry.last_accessed = datetime.utcnow()
            else:
                # Create new
                cache_entry = QueryCache(
                    course_id=course_id,
                    query_text=query,
                    query_hash=query_hash,
                    query_type=query_type,
                    retrieved_chunks=retrieved_chunks,
                    answer=answer,
                    sources=sources,
                    hit_count=0
                )
                db.add(cache_entry)
            
            db.commit()
            print(f"[CACHE] Stored answer for: {query[:50]}")
            
        except Exception as e:
            print(f"[CACHE] Storage failed: {e}")
            db.rollback()


class AdvancedHybridRAG:
    """
    Main Hybrid RAG Service with all advanced features
    """
    
    def __init__(self):
        self._embeddings = None
        self._text_splitter = None
        self._retriever = None
        self._initialized = False
    
    def _ensure_initialized(self):
        """Initialize components lazily"""
        if self._initialized:
            return
        
        # Initialize embeddings
        self._embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={
                'normalize_embeddings': True,
                'batch_size': 32
            }
        )
        
        # Initialize text splitter
        self._text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )
        
        # Initialize hybrid retriever
        self._retriever = HybridRetriever(self._embeddings)
        
        self._initialized = True
        print("[HYBRID RAG] Initialized successfully")
    
    @property
    def embeddings(self):
        self._ensure_initialized()
        return self._embeddings
    
    @property
    def retriever(self):
        self._ensure_initialized()
        return self._retriever
    
    def query_hybrid(
        self,
        db: Session,
        question: str,
        course_id: int,
        chat_history: Optional[List[dict]] = None,
        use_cache: bool = True
    ) -> Dict:
        """
        Advanced hybrid RAG query with all features.
        
        Pipeline:
        1. Check cache
        2. Classify query
        3. Expand query
        4. Hybrid retrieval
        5. Re-ranking
        6. Deduplication
        7. Smart context building
        8. Structured prompting
        9. LLM generation
        10. Cache result
        
        Returns: {answer: str, sources: list, metadata: dict}
        """
        self._ensure_initialized()
        chat_history = chat_history or []
        
        try:
            # STEP 1: Check cache
            if use_cache:
                cached = CacheManager.get_cached_answer(db, question, course_id)
                if cached:
                    return cached
            
            # STEP 2: Query understanding
            query_type = QueryUnderstanding.classify_query(question)
            print(f"[QUERY] Type: {query_type}")
            
            # STEP 3: Query expansion
            query_variations = QueryUnderstanding.expand_query(question)
            print(f"[QUERY] Variations: {len(query_variations)}")
            
            # STEP 4: Hybrid retrieval (try multiple variations)
            all_chunks = []
            for variation in query_variations:
                chunks = self.retriever.hybrid_search(
                    db, variation, course_id, top_k=5
                )
                all_chunks.extend(chunks)
            
            # STEP 5 & 6: Re-ranking and deduplication
            deduped_chunks = SmartContextBuilder.deduplicate_chunks(all_chunks)
            
            # FALLBACK: If no results, try keyword-only or vector-only
            if not deduped_chunks:
                print("[HYBRID RAG] No results, trying fallback...")
                keyword_only = self.retriever.keyword_search(db, question, course_id, top_k=5)
                if keyword_only:
                    deduped_chunks = [(c, s, 'keyword') for c, s in keyword_only]
                else:
                    vector_only = self.retriever.vector_search(db, question, course_id, top_k=5)
                    deduped_chunks = [(c, s, 'vector') for c, s in vector_only]
            
            if not deduped_chunks:
                return {
                    "answer": "Answer not found in the provided material",
                    "sources": [],
                    "metadata": {"query_type": query_type, "method": "no_results"}
                }
            
            # STEP 7: Smart context building
            context_data = SmartContextBuilder.build_context(
                deduped_chunks,
                query_type,
                max_chunks=5,
                max_chars=3000
            )
            
            # STEP 8: Structured prompting
            prompt_text = PromptBuilder.build_prompt(
                question,
                context_data["context"],
                query_type
            )
            
            # STEP 9: LLM generation
            answer = self._generate_answer(prompt_text, chat_history)
            
            # STEP 10: Cache result
            if use_cache and "not found" not in answer.lower():
                CacheManager.cache_answer(
                    db, question, course_id, query_type,
                    answer, context_data["sources"],
                    retrieved_chunks=[c.id for c, _, _ in deduped_chunks]
                )
            
            return {
                "answer": answer,
                "sources": context_data["sources"],
                "metadata": {
                    **context_data["metadata"],
                    "cached": False
                }
            }
            
        except Exception as e:
            print(f"[HYBRID RAG] Query failed: {e}")
            import traceback
            traceback.print_exc()
            
            # Graceful fallback
            return {
                "answer": "An error occurred while processing your query. Please try again.",
                "sources": [],
                "metadata": {"error": str(e)}
            }
    
    def _generate_answer(self, prompt: str, chat_history: List[dict]) -> str:
        """Generate answer using LLM"""
        try:
            # Choose LLM
            if settings.USE_OPENROUTER:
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
            
            # Convert chat history
            messages = []
            for msg in chat_history:
                if msg.get("role") == "user":
                    messages.append(HumanMessage(content=msg.get("content", "")))
                elif msg.get("role") == "assistant":
                    messages.append(AIMessage(content=msg.get("content", "")))
            
            # Add current prompt
            messages.append(HumanMessage(content=prompt))
            
            # Generate
            response = llm.invoke(messages)
            return response.content
            
        except Exception as e:
            print(f"[LLM] Generation failed: {e}")
            return "An error occurred while generating the answer."


    def query_hybrid_enhanced(
        self,
        db: Session,
        question: str,
        course_id: int,
        chat_history: Optional[List[dict]] = None,
        use_cache: bool = True,
        use_async: bool = True,
        use_filter: bool = True,
        use_postprocess: bool = True,
        use_length_enforcer: bool = True,
        min_similarity: float = 0.5,
        min_words: int = 120
    ) -> Dict:
        """
        Enhanced hybrid RAG with modular enhancements.
        
        Args:
            db: Database session
            question: User question
            course_id: Course ID
            chat_history: Chat history
            use_cache: Enable caching
            use_async: Enable parallel retrieval (2x faster)
            use_filter: Enable relevance filtering
            use_postprocess: Enable answer cleaning
            use_length_enforcer: Enable answer length guidance
            min_similarity: Minimum similarity threshold (default 0.5)
            min_words: Minimum words in answer (default 120)
        
        Returns: {answer, sources, metadata}
        """
        from .rag_enhancements_modular import (
            AsyncRetriever,
            RelevanceFilter,
            AnswerPostProcessor,
            AnswerLengthEnforcer,
            combine_search_results
        )
        
        self._ensure_initialized()
        chat_history = chat_history or []
        
        print(f"[ENHANCED] Async={use_async}, Filter={use_filter}, PostProcess={use_postprocess}, Length={use_length_enforcer}")
        
        try:
            # STEP 1: Check cache
            if use_cache:
                cached = CacheManager.get_cached_answer(db, question, course_id)
                if cached:
                    print("[ENHANCED] Cache hit!")
                    return cached
            
            # STEP 2: Query understanding
            query_type = QueryUnderstanding.classify_query(question)
            print(f"[ENHANCED] Query type: {query_type}")
            
            # STEP 3: Query expansion
            query_variations = QueryUnderstanding.expand_query(question)
            
            # STEP 4: Hybrid retrieval (ENHANCED with async if enabled)
            all_chunks = []
            
            for variation in query_variations:
                if use_async:
                    # ENHANCEMENT: Parallel retrieval
                    keyword_results, vector_results = AsyncRetriever.parallel_search(
                        self.retriever, db, variation, course_id, top_k=5
                    )
                    chunks = combine_search_results(keyword_results, vector_results)
                else:
                    # Original sequential
                    chunks = self.retriever.hybrid_search(db, variation, course_id, top_k=5)
                
                all_chunks.extend(chunks)
            
            # STEP 5: Deduplication
            deduped_chunks = SmartContextBuilder.deduplicate_chunks(all_chunks)
            
            # Fallback if no results
            if not deduped_chunks:
                print("[ENHANCED] No results, trying fallback...")
                keyword_only = self.retriever.keyword_search(db, question, course_id, top_k=5)
                if keyword_only:
                    deduped_chunks = [(c, s, 'keyword') for c, s in keyword_only]
                else:
                    vector_only = self.retriever.vector_search(db, question, course_id, top_k=5)
                    deduped_chunks = [(c, s, 'vector') for c, s in vector_only]
            
            if not deduped_chunks:
                return {
                    "answer": "Answer not found in the provided material",
                    "sources": [],
                    "metadata": {"query_type": query_type, "method": "no_results"}
                }
            
            # STEP 6: ENHANCEMENT - Relevance filtering (if enabled)
            if use_filter:
                deduped_chunks = RelevanceFilter.filter_by_similarity(
                    deduped_chunks, min_similarity=min_similarity
                )
            
            # STEP 7: Smart context building
            context_data = SmartContextBuilder.build_context(
                deduped_chunks,
                query_type,
                max_chunks=5,
                max_chars=3000
            )
            
            # STEP 8: Structured prompting
            prompt_text = PromptBuilder.build_prompt(
                question,
                context_data["context"],
                query_type
            )
            
            # STEP 9: ENHANCEMENT - Add length guidance (if enabled)
            if use_length_enforcer:
                prompt_text = AnswerLengthEnforcer.add_length_guidance_to_prompt(
                    prompt_text, query_type, min_words=min_words
                )
            
            # STEP 10: LLM generation
            answer = self._generate_answer(prompt_text, chat_history)
            
            # STEP 11: ENHANCEMENT - Post-process answer (if enabled)
            if use_postprocess:
                answer = AnswerPostProcessor.clean_answer(answer)
            
            # STEP 12: ENHANCEMENT - Check length (if enabled)
            if use_length_enforcer:
                answer = AnswerLengthEnforcer.ensure_min_length(answer, min_words=min_words)
            
            # STEP 13: Cache result
            if use_cache and "not found" not in answer.lower():
                CacheManager.cache_answer(
                    db, question, course_id, query_type,
                    answer, context_data["sources"],
                    retrieved_chunks=[c.id for c, _, _ in deduped_chunks]
                )
            
            return {
                "answer": answer,
                "sources": context_data["sources"],
                "metadata": {
                    **context_data["metadata"],
                    "cached": False,
                    "enhancements": {
                        "async": use_async,
                        "filter": use_filter,
                        "postprocess": use_postprocess,
                        "length_enforcer": use_length_enforcer
                    }
                }
            }
            
        except Exception as e:
            print(f"[ENHANCED] Query failed: {e}")
            import traceback
            traceback.print_exc()
            
            # Graceful fallback to original method
            print("[ENHANCED] Falling back to original query_hybrid...")
            return self.query_hybrid(db, question, course_id, chat_history, use_cache)


# Global instance
hybrid_rag_service = AdvancedHybridRAG()
