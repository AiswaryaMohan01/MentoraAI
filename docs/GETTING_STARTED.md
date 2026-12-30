# MentoraAI - Setup & Usage Guide

## 🚀 Quick Start

### Prerequisites
1. **Python 3.8+** installed - [Download](https://www.python.org/downloads/)
2. **Node.js 16+** installed - [Download](https://nodejs.org/)
3. **PostgreSQL** running on localhost:5432
   - Database name: `mentora_ai`
   - Username: `postgres`
   - Password: Set by `POSTGRES_PASSWORD` in your local environment file

### First Time Setup

#### Step 1: Setup Backend
1. Double-click `SETUP_BACKEND.bat`
2. Wait for dependencies to install (may take 2-3 minutes)
3. Database tables will be created automatically

#### Step 2: Setup Frontend
1. Double-click `SETUP_FRONTEND.bat`
2. Wait for npm packages to install (may take 3-5 minutes)

### Running the Application

#### Start Backend Server
1. Double-click `START_BACKEND.bat`
2. Wait for message: "Application startup complete"
3. Backend runs at: http://localhost:8000
4. Keep this window open

#### Start Frontend Server
1. Open a NEW window
2. Double-click `START_FRONTEND.bat`
3. Wait for message: "Ready in X.Xs"
4. Frontend runs at: http://localhost:3000 or http://localhost:3001
5. Keep this window open

### Using the Application

#### First Time Registration
1. Open browser to http://localhost:3000 (or 3001)
2. You'll be redirected to `/login`
3. Click **"Create Account"** or toggle to Register mode
4. Fill in:
   - **Name**: Your full name
   - **Email**: Your email address
   - **Password**: Choose a secure password
   - **Role**: Select "Teacher" or "Student"
5. Click **"Create Account"**
6. You'll see: "Account created! Please log in."

#### Login
1. Enter your email and password
2. Click **"Sign In"**
3. You'll be redirected to your dashboard

---

## 📚 Features

### For Teachers
1. **Create Courses**
   - Click "New Course" button
   - Enter course name and description
   - Click "Create"

2. **Upload Materials**
   - Go to "Courses" tab
   - Click on a course card to select it
   - Go to "Materials" tab
   - Drag & drop PDF/TXT/MD files or click to upload
   - System automatically:
     - Extracts text and chunks it
     - Generates Q&A pairs using AI
     - Indexes for vector search
     - Stores in database

3. **Create Exams**
   - Select a course
   - Go to "Exams" tab
   - Create exam with duration
   - Add questions manually OR use AI generation
   - AI can generate questions from topic keywords

4. **View Analytics**
   - Select a course
   - Go to "Analytics" tab
   - See student performance, average scores, etc.

### For Students
1. **Enroll in Courses**
   - Dashboard shows available courses
   - Click "Enroll" on any course

2. **AI Chat Tutor**
   - Click "AI Chat Tutor" from dashboard
   - Select course from dropdown
   - Ask questions about course materials
   - AI answers using:
     - **Pre-generated Q&A** (fast, <1 sec) if question matches
     - **Dynamic RAG** (2-3 sec) for complex/unique questions
   - Citations show source documents and page numbers

3. **Take Exams**
   - Go to "Take an Exam"
   - Select a course
   - Choose an exam
   - Answer MCQ questions
   - Submit when done
   - See results immediately with rank

4. **View Results**
   - Check past exam scores
   - See rankings
   - View analytics

---

## 🔧 Troubleshooting

### "Something went wrong" on Login/Register

**Cause**: Backend server not running

**Fix**:
1. Make sure PostgreSQL is running
2. Run `START_BACKEND.bat`
3. Wait for "Application startup complete"
4. Try login again

### Backend won't start - "Database connection failed"

**Fix**:
1. Open pgAdmin or PostgreSQL
2. Make sure database `mentora_ai` exists
3. If not, create it:
   ```sql
   CREATE DATABASE mentora_ai;
   ```
4. Check credentials in `backend\.env` match your PostgreSQL

### Frontend shows "Network Error"

**Fix**:
1. Check backend is running (should see "Application startup complete")
2. Check URL in browser console for errors
3. Verify `frontend\.env.local` has:
   ```
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

### "Port 3000 is in use"

**Normal**: Frontend automatically uses port 3001
- Just use http://localhost:3001 instead

### Upload fails / Chat doesn't work

**Fix**:
1. Check backend logs for errors
2. Ensure OpenAI API key is valid in `backend\.env`
3. Check that course has uploaded materials

---

## 📁 Project Structure

```
MentoraAI/
├── backend/
│   ├── app/
│   │   ├── models/        # Database models
│   │   ├── routers/       # API endpoints
│   │   ├── services/      # RAG, AI services
│   │   └── schemas/       # Pydantic schemas
│   ├── documents/         # Uploaded files
│   ├── vector_db/         # ChromaDB storage
│   └── .env              # Backend config
├── frontend/
│   ├── app/
│   │   ├── (auth)/       # Login/register pages
│   │   ├── (protected)/  # Student/teacher dashboards
│   │   └── components/   # Reusable UI components
│   └── .env.local        # Frontend config
└── *.bat                 # Setup/start scripts
```

---

## 🛠️ Tech Stack

**Backend**:
- FastAPI (Python)
- PostgreSQL (main database)
- ChromaDB (vector database)
- OpenAI GPT-4o-mini (LLM)
- LangChain (RAG)

**Frontend**:
- Next.js 14 (React)
- TypeScript
- Tailwind CSS
- Axios

---

## 📞 Support

### Common Issues

1. **"Table already exists" error**
   - Safe to ignore - tables already created

2. **File upload slow**
   - Normal for large PDFs
   - Q&A generation happens in background
   - Check "is_indexed" status in Materials

3. **Chat gives generic answers**
   - Make sure course has indexed materials
   - Check materials show "Indexed ✓" badge

### Getting Help

Check the following logs:
- Backend: Terminal window running START_BACKEND.bat
- Frontend: Terminal window running START_FRONTEND.bat
- Browser Console: F12 → Console tab

---

## ✅ Feature Checklist

- [x] Teacher course creation
- [x] Multi-file document upload with progress
- [x] Hybrid Q&A RAG system (pre-generated + dynamic)
- [x] Student chat with citations
- [x] Exam creation (manual + AI-generated questions)
- [x] Student exam taking with timer
- [x] Results with rankings
- [x] Analytics dashboard
- [x] PYQ analysis
- [x] Course enrollment system

---

**Enjoy using MentoraAI! 🎓✨**
