# TalentLens AI

**Recruitment Intelligence | Resume Screening | Job Matching**

TalentLens AI is a recruitment intelligence platform designed to help recruiters analyze job descriptions, extract candidate information from resumes, and evaluate candidates against job requirements.

## Features

### Resume Screening
- Upload individual or multiple resumes.
- Supports PDF and DOCX formats.
- Extracts candidate information, education, experience, skills, and projects.
- Handles individual file-processing failures during bulk uploads.

### Job Description Analysis
- Analyzes job descriptions.
- Extracts job titles, required skills, preferred skills, and responsibilities.
- Generates structured job information for candidate matching.

### Resume Matching
- Matches individual candidates against job requirements.
- Calculates an overall compatibility score.
- Displays matched and missing skills.
- Provides score components and explanations.

### Bulk Candidate Matching
- Matches multiple resumes against a single job description.
- Ranks assessed candidates.
- Displays comparative matching results.
- Supports candidate shortlisting.

**Note:** Shortlist selections currently remain in frontend application state and are not permanently stored.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, JavaScript |
| Build Tool | Vite |
| Backend | Python, FastAPI |
| Validation | Pydantic |
| Resume Parsing | pypdf, python-docx |
| OCR | Tesseract, pytesseract |
| PDF Processing | pdf2image, Poppler |
| Testing | pytest |

## Project Structure

```text
TalentLens-AI/
├── app/
│   ├── main.py
│   ├── schemas/
│   └── services/
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
├── tests/
├── uploads/
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/officialramiz143-byte/TalentLens-AI.git
cd TalentLens-AI
```

### 2. Set Up Backend

Create a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install OCR and PDF system dependencies on Kali/Debian/Ubuntu:

```bash
sudo apt update
sudo apt install -y tesseract-ocr poppler-utils
```

Start the backend:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend: http://127.0.0.1:8000

API Documentation: http://127.0.0.1:8000/docs

### 3. Set Up Frontend

Open another terminal:

```bash
cd ~/TalentLens-AI/frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Running Tests

From the project root:

```bash
python -m pytest -q
```

## Current Scope

- Individual resume screening
- Bulk resume screening
- Job description analysis
- Candidate matching and scoring
- Comparative candidate ranking
- Frontend-based shortlisting

Candidate records and shortlist selections are not currently persisted in a database.

## Future Improvements

- Database integration
- Persistent candidate management
- Authentication and authorization
- Exportable candidate evaluation reports
- Advanced recruitment analytics

## Author

**Ramiz**

GitHub: [officialramiz143-byte](https://github.com/officialramiz143-byte)

