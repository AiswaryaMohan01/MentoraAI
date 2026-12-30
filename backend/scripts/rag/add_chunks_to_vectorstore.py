"""Re-index documents to add original chunks to vector store"""
import sys
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from app.database.connection import SessionLocal
from app.models.material import Material
from app.services.rag_service import RAGService
from langchain_core.documents import Document

db = SessionLocal()
rag = RAGService()

try:
    # Get all indexed materials for course 5
    materials = db.query(Material).filter(
        Material.course_id == 5,
        Material.is_indexed == 1
    ).all()
    
    print(f"Found {len(materials)} indexed materials\n")
    
    vectorstore = rag._get_vectorstore(course_id=5)
    total_chunks_added = 0
    
    for material in materials:
        if not os.path.exists(material.file_path):
            print(f"⚠ Skipping {material.file_name} - file not found")
            continue
        
        print(f"Processing: {material.file_name}")
        
        # Extract and chunk the document
        pages = rag.extract_text(material.file_path)
        chunk_documents = []
        
        for text, page_num in pages:
            chunks = rag.text_splitter.split_text(text)
            
            for chunk in chunks:
                chunk_doc = Document(
                    page_content=chunk,
                    metadata={
                        "course_id": 5,
                        "material_id": material.id,
                        "source": material.file_name,
                        "page": page_num,
                        "type": "chunk"
                    }
                )
                chunk_documents.append(chunk_doc)
        
        # Add to vector store
        if chunk_documents:
            vectorstore.add_documents(chunk_documents)
            total_chunks_added += len(chunk_documents)
            print(f"  ✓ Added {len(chunk_documents)} chunks")
    
    print(f"\n✅ Successfully added {total_chunks_added} document chunks to vector store!")
    print("Now the RAG system can generate LLM answers from the actual document content.")
    
finally:
    db.close()
