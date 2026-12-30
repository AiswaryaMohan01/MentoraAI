# MENTORA AI - COMPLETE TECHNICAL STACK

## 📋 Project Overview

**Project Name:** Mentora AI  
**Type:** AI-Powered Learning Management System (LMS)  
**Architecture:** Full-Stack Web Application with RAG (Retrieval-Augmented Generation)  
**Deployment:** Development (Local) / Production-Ready

---

## 🏗️ ARCHITECTURE OVERVIEW

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                              │
│  Next.js 14 + React 18 + TypeScript + TailwindCSS              │
│  (http://localhost:3000)                                         │
└──────────────────────────┬──────────────────────────────────────┘
                           │ REST API / JSON
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│                     API GATEWAY LAYER                            │
│  FastAPI + Python 3.13 + Uvicorn ASGI Server                   │
│  (http://localhost:8000)                                         │
└─────┬──────────────┬──────────────┬──────────────┬─────────────┘
      │              │              │              │
      ↓              ↓              ↓              ↓
┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐
│PostgreSQL│  │ ChromaDB │  │ OpenAI   │  │File Storage  │
│Database  │  │Vector DB │  │API       │  │(Documents)   │
└──────────┘  └──────────┘  └──────────┘  └──────────────┘
```

---

## 🎨 FRONTEND STACK

### **Core Framework**
- **Next.js 14.2.x** (App Router)
  - Server-Side Rendering (SSR)
  - Client-Side Rendering (CSR)
  - Route Groups for auth protection
  - API Routes (optional)
  
- **React 18.x**
  - Functional Components
  - React Hooks (useState, useEffect, useRef, etc.)
  - Context API (if used)

### **Language**
- **TypeScript 5.x**
  - Static typing
  - Type-safe API calls
  - Interface definitions

### **Styling**
- **TailwindCSS 3.x**
  - Utility-first CSS
  - Responsive design
  - Custom color palette (slate/indigo theme)
  - Dark mode by default

- **PostCSS**
  - CSS processing
  - Autoprefixer

### **UI Components**
- **Lucide React** (Icons)
  - 1000+ SVG icons
  - Tree-shakable

- **React Hot Toast**
  - Toast notifications
  - Success/error feedback

- **Chart.js 4.x + React-ChartJS-2**
  - Line charts (score trends)
  - Bar charts (per-course averages)
  - Doughnut charts (pass/fail ratio)

### **State Management**
- **React State (useState/useEffect)**
  - Local component state
  - No Redux (not needed for this scale)

### **HTTP Client**
- **Axios 1.x**
  - REST API calls
  - Request/Response interceptors
  - JWT token injection
  - Error handling

### **Authentication**
- **JWT (JSON Web Tokens)**
  - Stored in cookies
  - Auto-refresh on 401 errors
  - Role-based access (teacher/student)

### **Routing**
- **Next.js App Router**
  - File-based routing
  - Dynamic routes
  - Route groups: `(auth)` and `(protected)`
  - Middleware for auth guards

### **Build Tools**
- **Next.js Built-in Bundler** (Turbopack/Webpack)
- **TypeScript Compiler (tsc)**
- **ESLint** (code quality)

---

## ⚙️ BACKEND STACK

### **Core Framework**
- **FastAPI 0.115.x**
  - Async/await support
  - Auto-generated OpenAPI docs (`/docs`)
  - Pydantic validation
  - Dependency injection

### **Language**
- **Python 3.13**
  - Type hints
  - Async functions
  - Modern syntax

### **Web Server**
- **Uvicorn 0.32.x** (ASGI server)
  - Hot reload in development
  - Production-ready

### **ORM (Object-Relational Mapping)**
- **SQLAlchemy 2.0.x**
  - ORM models
  - Query builder
  - Database migrations (via Alembic, if added)
  - Connection pooling

### **Database Driver**
- **psycopg2-binary 2.9.x**
  - PostgreSQL adapter for Python

### **Authentication & Security**
- **python-jose 3.3.x**
  - JWT token creation/validation
  
- **passlib 1.7.x + bcrypt**
  - Password hashing
  - 72-char limit handling
  - Salt generation

- **python-multipart**
  - File upload support

### **Configuration Management**
- **pydantic-settings 2.x**
  - Environment variable loading
  - `.env` file support
  - Type validation

---

## 🤖 AI & RAG STACK

### **LLM Provider**
- **OpenAI API**
  - Model: `gpt-4o-mini` (default)
  - Alternative: `gpt-4`, `gpt-3.5-turbo`
  - Chat completions
  - Embeddings: `text-embedding-3-small`

### **LangChain Ecosystem**
- **langchain 0.1.20**
  - Core framework
  - LangChain Expression Language (LCEL)

- **langchain-openai 0.1.8**
  - OpenAI LLM integration
  - ChatOpenAI wrapper
  - OpenAIEmbeddings

- **langchain-community 0.0.38**
  - Document loaders
  - VectorStore implementations

- **langchain-text-splitters 0.0.1**
  - RecursiveCharacterTextSplitter
  - Chunk size: 1000 chars
  - Overlap: 200 chars

- **langchain-chroma** (latest)
  - ChromaDB vector store integration

### **Vector Database**
- **ChromaDB 0.5.x**
  - Persistent storage
  - Cosine similarity search
  - Auto-persist on disk
  - No external server needed

### **Document Processing**
- **pypdf 5.x**
  - PDF text extraction
  - Page-by-page parsing

- **python-docx 1.x**
  - DOCX file parsing
  - Paragraph extraction

### **RAG Pipeline**
```
Document Upload
    ↓
Text Extraction (pypdf/python-docx)
    ↓
Text Splitting (RecursiveCharacterTextSplitter)
    ↓
Embedding Generation (OpenAI Embeddings)
    ↓
Vector Storage (ChromaDB)
    ↓
Semantic Search (on student query)
    ↓
Context Retrieval (top-k chunks)
    ↓
LLM Answer Generation (OpenAI)
```

---

## 💾 DATABASE STACK

### **Primary Database**
- **PostgreSQL 16.x**
  - Relational database
  - ACID compliance
  - Full-text search (if needed)
  - JSON support

### **Database Schema**

**Tables:**
1. **users**
   - id (SERIAL PRIMARY KEY)
   - name, email, password_hash
   - role (ENUM: teacher/student)
   - created_at (TIMESTAMP)

2. **courses**
   - id, course_name, description
   - teacher_id (FK → users)

3. **enrollments**
   - id, student_id (FK), course_id (FK)
   - enrolled_at

4. **materials**
   - id, course_id (FK)
   - file_name, file_path, file_type
   - file_size, is_indexed
   - uploaded_at

5. **exams**
   - id, course_id (FK)
   - exam_title, exam_date
   - duration_minutes, created_at

6. **questions**
   - id, exam_id (FK)
   - question_text
   - option_a, option_b, option_c, option_d
   - correct_answer, marks

7. **results**
   - id, student_id (FK), exam_id (FK)
   - score, total_marks, rank
   - answers (JSON), submitted_at

8. **assignments**
   - id, course_id (FK)
   - title, description, due_date

### **Vector Database**
- **ChromaDB**
  - Storage: `./vector_db/`
  - Collections: per-course document embeddings
  - Metadata: source file, page numbers
  - Similarity: Cosine

---

## 📦 FILE STORAGE

### **Document Storage**
- **Local File System**
  - Path: `./documents/`
  - Formats: PDF, DOCX
  - Max size: 20 MB (configurable)

### **Vector Storage**
- **ChromaDB Persist Directory**
  - Path: `./vector_db/`
  - Auto-persist on write

---

## 🔐 SECURITY

### **Authentication**
- JWT (HS256 algorithm)
- 60-minute token expiration
- HTTP-only cookies (frontend)

### **Authorization**
- Role-based access control (RBAC)
- Teacher endpoints: course creation, material upload, exam creation
- Student endpoints: enrollment, chat, exam taking

### **Password Security**
- bcrypt hashing
- 10 rounds (default)
- 72-character limit

### **CORS**
- Allowed origins: localhost:3000, localhost:3001
- Credentials: enabled

### **Input Validation**
- Pydantic schemas
- File type validation
- File size limits

---

## 🧪 DEVELOPMENT TOOLS

### **Backend**
- **Python Virtual Environment (venv)**
- **pip** (package manager)
- **requirements.txt** (dependency management)

### **Frontend**
- **npm 10.x** (package manager)
- **package.json** (dependency management)
- **ESLint** (linting)
- **TypeScript Compiler** (type checking)

### **API Testing**
- **FastAPI Swagger UI** (`/docs`)
- **ReDoc** (`/redoc`)

### **Database Tools**
- **pgAdmin 4** (GUI)
- **psql** (CLI)

---

## 🚀 DEPLOYMENT STACK

### **Development**
- Backend: `uvicorn app.main:app --reload`
- Frontend: `npm run dev`
- Database: Local PostgreSQL

### **Production-Ready Options**

**Backend:**
- **Docker** + **docker-compose**
- **Gunicorn** (production ASGI server)
- **Nginx** (reverse proxy)

**Frontend:**
- **Vercel** (recommended for Next.js)
- **Netlify**
- **Docker** (static export)

**Database:**
- **AWS RDS PostgreSQL**
- **DigitalOcean Managed Database**
- **Supabase**

**Vector DB:**
- **Pinecone** (managed vector DB)
- **Weaviate** (self-hosted)
- **ChromaDB** (current local setup)

---

## 📊 KEY DEPENDENCIES

### **Backend (`requirements.txt`)**
```txt
fastapi==0.115.5
uvicorn==0.32.1
sqlalchemy==2.0.36
psycopg2-binary==2.9.10
pydantic-settings==2.6.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.17
langchain==0.1.20
langchain-openai==0.1.8
langchain-community==0.0.38
langchain-chroma
langchain-text-splitters==0.0.1
chromadb==0.5.23
openai==1.57.2
pypdf==5.1.0
python-docx==1.1.2
```

### **Frontend (`package.json`)**
```json
{
  "dependencies": {
    "next": "14.2.21",
    "react": "^18",
    "react-dom": "^18",
    "axios": "^1.7.9",
    "react-hot-toast": "^2.4.1",
    "lucide-react": "^0.469.0",
    "react-chartjs-2": "^5.3.0",
    "chart.js": "^4.4.7"
  },
  "devDependencies": {
    "typescript": "^5",
    "@types/node": "^20",
    "@types/react": "^18",
    "@types/react-dom": "^18",
    "postcss": "^8",
    "tailwindcss": "^3.4.1",
    "eslint": "^8",
    "eslint-config-next": "14.2.21"
  }
}
```

---

## 🌐 API ARCHITECTURE

### **RESTful Endpoints**

**Authentication:**
- `POST /auth/register`
- `POST /auth/login`

**Student Routes (`/student/*`):**
- `GET /student/courses` - Enrolled courses
- `GET /student/courses/available` - Browse courses
- `POST /student/courses/{id}/enroll` - Enroll in course
- `GET /student/courses/{id}/materials` - Course materials
- `POST /student/chat` - AI chat (RAG)
- `GET /student/courses/{id}/exams` - Available exams
- `GET /student/exams/{id}/questions` - Exam questions
- `POST /student/exams/submit` - Submit exam
- `GET /student/results` - My results
- `GET /student/results/{exam_id}/leaderboard` - Exam rankings
- `GET /student/analytics` - Performance analytics
- `POST /student/courses/{id}/pyq-analysis` - PYQ analysis

**Teacher Routes:**
- `POST /courses/create`
- `POST /materials/upload`
- `POST /exams/create`
- `POST /exams/add-question`
- `GET /analytics/course/{id}`

---

## 🎯 PERFORMANCE OPTIMIZATIONS

### **Frontend**
- Next.js automatic code splitting
- Image optimization (Next.js Image)
- Lazy loading components
- React memoization (if needed)

### **Backend**
- SQLAlchemy connection pooling
- Async/await for I/O operations
- Background tasks (FastAPI BackgroundTasks)
- Vector DB caching (ChromaDB)

### **Database**
- Indexed foreign keys
- Query optimization
- Connection pooling

---

## 📈 SCALABILITY CONSIDERATIONS

### **Current (MVP):**
- Local PostgreSQL
- Local ChromaDB
- Single server deployment

### **Future (Production):**
- Managed PostgreSQL (AWS RDS)
- Pinecone/Weaviate (managed vector DB)
- Redis (caching layer)
- CDN (static assets)
- Load balancer
- Horizontal scaling (multiple backend instances)

---

## 🔧 ENVIRONMENT VARIABLES

```env
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/mentora_ai

# Security
SECRET_KEY=<random-secret>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# Vector DB
CHROMA_PERSIST_DIRECTORY=./vector_db

# File Upload
UPLOAD_DIR=./documents
MAX_FILE_SIZE_MB=20

# RAG Settings
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K_RESULTS=5

# CORS
ALLOWED_ORIGINS=["http://localhost:3000"]
```

---

## 📝 SUMMARY

**Mentora AI** is built using:
- ✅ Modern full-stack TypeScript/Python architecture
- ✅ AI-powered RAG system with OpenAI + ChromaDB
- ✅ Scalable relational + vector database design
- ✅ Production-ready security (JWT, bcrypt, CORS)
- ✅ Developer-friendly with auto-generated docs
- ✅ Responsive UI with TailwindCSS
- ✅ Real-time analytics with Chart.js

**Total Tech Stack Count:** 40+ technologies/libraries
