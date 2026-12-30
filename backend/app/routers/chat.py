from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from ..database.connection import get_db
from ..models.user import User
from ..models.course import Course, Enrollment
from ..schemas.chat import ChatQuery, ChatResponse, ChatSource
from ..utils.security import get_current_user
from ..services.rag_service import rag_service
from ..services.hybrid_rag_service import hybrid_rag_service
import httpx
from typing import Optional, List

router = APIRouter(prefix="/chat", tags=["AI Chat"])

class DifyChatRequest(BaseModel):
    question: str
    course_id: int
    dataset_id: str
    conversation_id: Optional[str] = None
    user_id: str


@router.post("/query", response_model=ChatResponse)
def chat_query(
    query: ChatQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Hybrid AI chat: Try pre-generated Q&A first, fallback to dynamic RAG.
    Returns answer with source citations.
    """
    if not query.course_id:
        raise HTTPException(status_code=400, detail="course_id is required")

    course = db.query(Course).filter(Course.id == query.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Students must be enrolled; teachers can access their own courses
    if current_user.role == "student":
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == query.course_id,
        ).first()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Not enrolled in this course")
    elif current_user.role == "teacher":
        if course.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")

    try:
        # Use hybrid query system (original)
        result = rag_service.query_hybrid(
            question=query.question,
            course_id=query.course_id,
            chat_history=query.chat_history,
            similarity_threshold=0.75
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        course_id=query.course_id,
    )


@router.post("/hybrid", response_model=ChatResponse)
def chat_hybrid(
    query: ChatQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    ADVANCED HYBRID RAG CHAT with:
    - Query understanding & classification
    - Keyword + Vector hybrid retrieval
    - Re-ranking & deduplication
    - Smart context building
    - Structured prompting
    - Anti-hallucination safeguards
    - Caching for performance
    - ENHANCEMENTS: Relevance filtering, confidence scoring, post-processing
    
    This is the new high-performance endpoint with all enhancements.
    """
    if not query.course_id:
        raise HTTPException(status_code=400, detail="course_id is required")

    course = db.query(Course).filter(Course.id == query.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Authorization check
    if current_user.role == "student":
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == query.course_id,
        ).first()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Not enrolled in this course")
    elif current_user.role == "teacher":
        if course.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")

    try:
        # Use ADVANCED hybrid RAG system with enhancements
        result = hybrid_rag_service.query_hybrid(
            db=db,
            question=query.question,
            course_id=query.course_id,
            chat_history=query.chat_history,
            use_cache=True,
            use_enhancements=True  # Enable all enhancements
        )
    except Exception as e:
        # Graceful fallback to original system
        print(f"[HYBRID RAG] Failed, falling back to original: {e}")
        try:
            result = rag_service.query_hybrid(
                question=query.question,
                course_id=query.course_id,
                chat_history=query.chat_history,
                similarity_threshold=0.75
            )
            # Add default confidence if not present
            if 'confidence' not in result:
                result['confidence'] = 'Medium'
            if 'metadata' not in result:
                result['metadata'] = {}
        except Exception as e2:
            raise HTTPException(status_code=500, detail=f"AI service error: {str(e2)}")

    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        course_id=query.course_id,
        confidence=result.get("confidence", "Medium"),
        metadata=result.get("metadata", {})
    )


@router.post("/enhanced", response_model=ChatResponse)
def chat_enhanced(
    query: ChatQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    use_async: bool = True,
    use_filter: bool = True,
    use_postprocess: bool = True,
    use_length_enforcer: bool = True,
):
    """
    MODULAR ENHANCED RAG CHAT - Pick your enhancements!
    
    Query parameters:
    - use_async: Enable parallel retrieval (2x faster) - default True
    - use_filter: Enable relevance filtering - default True
    - use_postprocess: Enable answer cleaning - default True
    - use_length_enforcer: Enable answer length guidance - default True
    
    This endpoint lets you toggle individual enhancements on/off!
    """
    if not query.course_id:
        raise HTTPException(status_code=400, detail="course_id is required")

    course = db.query(Course).filter(Course.id == query.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Authorization check
    if current_user.role == "student":
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == query.course_id,
        ).first()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Not enrolled in this course")
    elif current_user.role == "teacher":
        if course.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")

    try:
        # Use MODULAR ENHANCED hybrid RAG system
        result = hybrid_rag_service.query_hybrid_enhanced(
            db=db,
            question=query.question,
            course_id=query.course_id,
            chat_history=query.chat_history,
            use_cache=True,
            use_async=use_async,
            use_filter=use_filter,
            use_postprocess=use_postprocess,
            use_length_enforcer=use_length_enforcer,
            min_similarity=0.5,
            min_words=120
        )
    except Exception as e:
        # Graceful fallback to original hybrid
        print(f"[ENHANCED] Failed, falling back to hybrid: {e}")
        try:
            result = hybrid_rag_service.query_hybrid(
                db=db,
                question=query.question,
                course_id=query.course_id,
                chat_history=query.chat_history,
                use_cache=True
            )
        except Exception as e2:
            raise HTTPException(status_code=500, detail=f"AI service error: {str(e2)}")

    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        course_id=query.course_id,
        confidence=result.get("metadata", {}).get("confidence", "Medium"),
        metadata=result.get("metadata", {})
    )


@router.post("/dify")
async def chat_dify(
    req: DifyChatRequest,
    db: Session = Depends(get_db),
):
    """
    Direct Dify chat endpoint via app endpoint.
    Retrieves from dataset, extracts sources with relevance scores.
    """
    question = req.question
    course_id = req.course_id
    dataset_id = req.dataset_id
    conversation_id = req.conversation_id
    user_id = req.user_id

    if not course_id:
        raise HTTPException(status_code=400, detail="course_id is required")

    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if not dataset_id:
        dataset_id = course.dify_dataset_id
    
    if not dataset_id:
        raise HTTPException(status_code=400, detail="No dataset configured for this course")

    try:
        import os
        DIFY_BASE_URL = "http://localhost/v1"
        DIFY_APP_API_KEY = os.getenv("DIFY_APP_API_KEY", "app-xS3BIOJBcATfwVVwloxDoYZj")

        headers = {
            "Authorization": f"Bearer {DIFY_APP_API_KEY}",
            "Content-Type": "application/json",
        }

        import httpx

        # Try to retrieve context/sources from dataset
        records: List[dict] = []
        try:
            DIFY_DATASET_API_KEY = os.getenv("DIFY_DATASET_API_KEY", "dataset-iakSd21LMTbL7lWxfls42cdz")
            dataset_headers = {
                "Authorization": f"Bearer {DIFY_DATASET_API_KEY}",
                "Content-Type": "application/json",
            }

            with httpx.Client(timeout=30.0) as client:
                retrieve_response = client.post(
                    f"{DIFY_BASE_URL}/datasets/{dataset_id}/retrieve",
                    headers=dataset_headers,
                    json={
                        "query": req.question,
                        "retrieval_model": {
                            "search_method": "semantic_search",
                            "reranking_enable": False,
                            "top_k": 5,
                            "score_threshold_enabled": True,
                            "score_threshold": 0.3,
                        },
                    },
                )
            print(f"[DIFY RETRIEVE] status={retrieve_response.status_code}")
            print(f"[DIFY RETRIEVE] first_record={records[0] if records else 'empty'}")

            if retrieve_response.status_code == 200:
                retrieve_data = retrieve_response.json()
                records = retrieve_data.get("records", [])
        except Exception as e:
            print(f"[DIFY] Warning: Failed to retrieve sources: {e}")

        context = "\n\n---\n\n".join(
            r["segment"]["content"]
            for r in records
            if r.get("segment", {}).get("content")
        ) or "No relevant content found in course material."

        # Call Dify /chat-messages endpoint
        chat_payload = {
            "inputs": {"context": context},
            "query": question,
            "response_mode": "blocking",
            "user": user_id,
        }
        
        if conversation_id and conversation_id.strip() and conversation_id != "new":
            chat_payload["conversation_id"] = conversation_id
        print(f"[DIFY CONTEXT PREVIEW] length={len(context)} preview={context[:300]}")
        print(f"[DIFY PAYLOAD] {chat_payload}")

        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                f"{DIFY_BASE_URL}/chat-messages",
                headers=headers,
                json=chat_payload,
            )

        if response.status_code >= 400:
            raise Exception(f"Dify error: {response.status_code} {response.text}")

        dify_response = response.json()
        answer = dify_response.get("answer", "No response generated")
        new_conversation_id = dify_response.get("conversation_id", "")

        seen = set()
        sources = []
        for r in records:
            name = r.get("segment", {}).get("document", {}).get("name", "Course Material")
            if name not in seen and r.get("segment", {}).get("content"):
                seen.add(name)
                sources.append({"source": name, "content": "", "score": 0})

        print(f"[DIFY ANSWER] {dify_response.get('answer', '')[:300]}")
        return {
            "answer": dify_response.get("answer", ""),
            "conversation_id": dify_response.get("conversation_id", ""),
            "message_id": dify_response.get("id", ""),
            "chunks_used": len(records),
            "sources": sources,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")
