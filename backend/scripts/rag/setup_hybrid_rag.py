"""
HYBRID RAG SETUP SCRIPT
Run this once after deploying the hybrid RAG system
"""

import sys
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.services.create_hybrid_tables import create_hybrid_rag_tables

if __name__ == "__main__":
    print("=" * 60)
    print("HYBRID RAG SETUP")
    print("=" * 60)
    print()
    print("This script will:")
    print("1. Create document_chunks table")
    print("2. Create query_cache table")
    print("3. Create necessary indexes")
    print("4. Set up full-text search")
    print()
    
    response = input("Continue? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        try:
            create_hybrid_rag_tables()
            print()
            print("=" * 60)
            print("✅ SETUP COMPLETE")
            print("=" * 60)
            print()
            print("Next steps:")
            print("1. Restart the backend")
            print("2. Upload documents - they will be indexed automatically")
            print("3. Use /chat/hybrid endpoint for advanced RAG queries")
            print()
        except Exception as e:
            print(f"\n❌ Setup failed: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("Setup cancelled")
