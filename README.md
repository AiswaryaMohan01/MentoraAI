# 🧠 Mentora AI

**AI-powered learning platform** combining Retrieval-Augmented Generation (RAG) with a full-stack web application for intelligent tutoring, exam management, and student analytics.

![Stack](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)
![Stack](https://img.shields.io/badge/Next.js-black?style=flat&logo=next.js)
![Stack](https://img.shields.io/badge/PostgreSQL-316192?style=flat&logo=postgresql)
![Stack](https://img.shields.io/badge/OpenAI-412991?style=flat&logo=openai)
![Stack](https://img.shields.io/badge/LangChain-1C3C3C?style=flat)
![Stack](https://img.shields.io/badge/ChromaDB-FF6B35?style=flat)

---

## ✨ Features

### 👩‍🏫 For Teachers
- Create and manage courses
- Upload study materials (PDF, TXT, Markdown)
- AI auto-indexes documents for RAG-based tutoring
- Create MCQ exams manually or with AI generation
- View comprehensive student analytics & leaderboards

### 👨‍🎓 For Students
- Enroll in courses
- **AI Chat Tutor** — ask any question, get cited answers from course materials
- Take timed MCQ exams with auto-scoring
- View scores, ranks, and performance history
- Browse and study course materials

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (Next.js 14)                   │
│  Login  │  Student Dashboard  │  Teacher Dashboard  │  Chat │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API (JWT Auth)
┌────────────────────────▼────────────────────────────────────┐
│                   BACKEND (FastAPI)                         │
│  /auth  │  /courses  │  /materials  │  /chat  │  /exams    │
└────┬──────────────────────────┬──────────────────────────────┘
     │                          │
┌────▼────────┐        ┌────────▼──────────────────────────────┐
│ PostgreSQL  │        │         AI / RAG Layer                │
│  Users      │        │  LangChain + OpenAI + ChromaDB        │
│  Courses    │        │  Document → Chunk → Embed → Retrieve  │
│  Exams      │        │  Query → Semantic Search → LLM Answer │
│  Results    │        └───────────────────────────────────────┘
└─────────────┘
```

---

## 📁 Project Structure

```
mentora-ai/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application entry point
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── models/              # SQLAlchemy ORM models
│   │   │   ├── user.py          # User, UserRole
│   │   │   ├── course.py        # Course, Enrollment
│   │   │   ├── material.py      # Material (uploaded files)
│   │   │   └── exam.py          # Exam, Question, Result, Assignment
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── routers/             # API route handlers
│   │   │   ├── auth.py          # POST /auth/register, /auth/login
│   │   │   ├── courses.py       # Course & enrollment management
│   │   │   ├── materials.py     # File upload + RAG ingestion
│   │   │   ├── chat.py          # POST /chat/query (RAG pipeline)
│   │   │   ├── exams.py         # Exam CRUD + AI question generation
│   │   │   ├── results.py       # Exam results & rankings
│   │   │   └── analytics.py     # Course analytics
│   │   ├── services/
│   │   │   ├── rag_service.py   # Document ingestion & RAG query
│   │   │   └── ai_service.py    # MCQ generation, study planning
│   │   ├── database/
│   │   │   └── connection.py    # SQLAlchemy engine + session
│   │   └── utils/
│   │       ├── security.py      # JWT + password hashing
│   │       └── file_utils.py    # File validation & storage
│   ├── documents/               # Uploaded files storage
│   ├── vector_db/               # ChromaDB persistence
│   ├── scripts/
│   │   ├── database/            # Schema and migration utilities
│   │   ├── rag/                 # RAG maintenance utilities
│   │   └── *.bat                # Backend setup and repair scripts
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── (auth)/login/        # Login & registration page
│   │   └── (protected)/
│   │       ├── student/         # Student dashboard
│   │       ├── teacher/         # Teacher dashboard
│   │       ├── chat/            # AI chat tutor
│   │       └── exam/            # Exam interface
│   ├── components/
│   │   ├── Navbar.tsx
│   │   ├── Sidebar.tsx
│   │   └── AnalyticsChart.tsx   # Chart.js visualizations
│   ├── services/api.ts          # Axios API client
│   ├── utils/auth.ts            # JWT cookie management
│   ├── scripts/                 # Frontend setup and startup scripts
│   └── Dockerfile
├── docs/
│   ├── QUICK_START.md
│   ├── COMPLETE_STARTUP_GUIDE.md
│   ├── move-log.md
│   └── reports/
├── _review/
│   ├── diagnostics/
│   └── logs/
├── docker-compose.yml
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.11+**
- **Node.js 20+**
- **PostgreSQL 15+**
- **OpenAI API Key** ([get one here](https://platform.openai.com/api-keys))

---

### 1️⃣ Database Setup

```sql
-- Create the database in PostgreSQL
CREATE DATABASE mentora_ai;
```

Or with command line:
```bash
psql -U postgres -c "CREATE DATABASE mentora_ai;"
```

---

### 2️⃣ Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
```

Edit `.env` with your values:
```env
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/mentora_ai
SECRET_KEY=your-super-secret-key-minimum-32-characters
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4o-mini
```

```bash
# Start the backend server
uvicorn app.main:app --reload --port 8000
```

✅ The database tables are **auto-created** on first startup.

📖 API docs available at: **http://localhost:8000/docs**

---

### 3️⃣ Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create .env.local
cp .env.example .env.local
# Set: NEXT_PUBLIC_API_URL=http://localhost:8000

# Start development server
npm run dev
```

🌐 Open: **http://localhost:3000**

---

### 4️⃣ Docker (Full Stack)

```bash
# Set your OpenAI key
export OPENAI_API_KEY=sk-your-key-here

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend
```

Services:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## 🔌 API Reference

| Endpoint | Method | Auth | Description |
|---|---|---|---|
| `/auth/register` | POST | ❌ | Register teacher/student |
| `/auth/login` | POST | ❌ | Get JWT token |
| `/courses/create` | POST | Teacher | Create a course |
| `/courses/list` | GET | Any | List courses |
| `/courses/enroll` | POST | Student | Enroll in course |
| `/materials/upload` | POST | Teacher | Upload PDF/TXT |
| `/materials/course/{id}` | GET | Any | List materials |
| `/chat/query` | POST | Any | RAG AI chat |
| `/exams/create` | POST | Teacher | Create exam |
| `/exams/{id}/add-question` | POST | Teacher | Add MCQ question |
| `/exams/{id}/generate-questions` | POST | Teacher | AI generate MCQs |
| `/exams/submit` | POST | Student | Submit exam |
| `/results/my` | GET | Student | My results |
| `/results/exam/{id}` | GET | Any | Exam leaderboard |
| `/analytics/course/{id}` | GET | Teacher | Course analytics |

---

## 🔁 RAG Pipeline

```
Upload PDF/TXT
     │
     ▼
Extract Text (pdfplumber / pypdf)
     │
     ▼
Chunk Text (RecursiveCharacterTextSplitter, 1000 tokens, 200 overlap)
     │
     ▼
Generate Embeddings (OpenAI text-embedding-3-small)
     │
     ▼
Store in ChromaDB (per-course collection)

── Student asks question ──────────────────────
     │
     ▼
Embed Question
     │
     ▼
Semantic Search in ChromaDB (top-5 chunks)
     │
     ▼
Build Context + Conversation History
     │
     ▼
GPT-4o-mini generates answer with citations
     │
     ▼
Return {answer, sources[{content, source, page}]}
```

---

## 🔒 Security

- **JWT Authentication** — all protected endpoints require Bearer token
- **Role-Based Access Control** — Teacher/Student permissions enforced
- **Password Hashing** — bcrypt via passlib
- **File Validation** — only PDF, TXT, Markdown allowed
- **Rate Limiting** — via slowapi
- **CORS** — configured for frontend origins only

---

## 🗺️ Roadmap

- [x] Phase 1: Login, Materials, RAG Chat Tutor
- [x] Phase 2: Course management, Enrollment, Dashboards
- [x] Phase 3: MCQ Exam System, Rankings
- [x] Phase 4: AI Question Generation
- [ ] Phase 5: Voice Tutor, Assignment Grading, Plagiarism Detection

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14, TypeScript, Tailwind CSS, Chart.js |
| Backend | FastAPI, Python 3.11 |
| AI/RAG | LangChain, OpenAI GPT-4o-mini, text-embedding-3-small |
| Vector DB | ChromaDB (local) |
| Database | PostgreSQL + SQLAlchemy |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| Deployment | Docker + docker-compose |

---

## 📄 License

MIT License — built with ❤️ for students and educators.
