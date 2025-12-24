# AI Performance Auditor - Backend API

🚀 **AI-powered web performance analysis using Google Gemini AI**

## Overview

This FastAPI backend analyzes website performance and provides AI-powered optimization recommendations. It uses Google Gemini for intelligent code analysis and performance insights.

## Features

- ✅ Web scraping and resource analysis
- ✅ AI-powered performance recommendations (Gemini 2.0)
- ✅ Framework-specific optimizations (React/Angular/Vue)
- ✅ Bundle size analysis
- ✅ Image optimization suggestions
- ✅ Performance scoring (0-100)
- ✅ RESTful API with CORS support

## Tech Stack

- **Python 3.11+**
- **FastAPI** - Modern web framework
- **Google Gemini AI** - AI-powered analysis
- **BeautifulSoup4** - HTML parsing
- **aiohttp** - Async HTTP requests

## Setup

### 1. Install Dependencies

```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

pip install -r requirements.txt
```

### 2. Configure API Key

Create a `.env` file:

```
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

Get your free key at: https://makersuite.google.com/app/apikey

### 3. Run Locally

```bash
uvicorn main:app --reload --port 8000
```

API will be available at: `http://localhost:8000`

## API Endpoints

### `GET /`
Health check and API info

### `POST /analyze`
Analyze a website's performance

**Request:**
```json
{
  "url": "https://example.com"
}
```

**Response:**
```json
{
  "success": true,
  "metrics": {
    "score": 75,
    "loadTime": 2.3,
    "resourceCount": 42,
    "htmlSize": 156.8
  },
  "issues": [...],
  "ai_analysis": {
    "critical_issues": [...],
    "framework_specific": [...],
    "quick_wins": [...]
  }
}
```

### `GET /test`
Test with example.com

## Deployment (Render)

1. Push code to GitHub
2. Create new Web Service on Render
3. Connect repository
4. Set environment variable: `GEMINI_API_KEY`
5. Deploy!

## Local Testing

```bash
# Test health endpoint
curl http://localhost:8000/

# Test analysis
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

## Author

**Jiteshwar Nishad**
- Frontend Lead Developer + AI/ML Engineer
- 13+ years experience
- IIT Jodhpur M.Tech (AI/ML)

