from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
import google.generativeai as genai
import os
from dotenv import load_dotenv
import warnings
import asyncio
from typing import Optional, Dict, List, Any
import aiohttp
from bs4 import BeautifulSoup
import json
import re

warnings.filterwarnings("ignore", category=FutureWarning)
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY or GEMINI_API_KEY == "your_api_key_here":
    print("WARNING: GEMINI_API_KEY not set properly in .env file")
else:
    genai.configure(api_key=GEMINI_API_KEY)

app = FastAPI(
    title="AI Performance Auditor API",
    description="AI-powered web performance analysis with Gemini",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://jiteshwarn.github.io",
        "http://localhost:3000",
        "http://localhost:3001",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Performance analysis context for AI
PERFORMANCE_CONTEXT = """
You are an expert Frontend Performance Auditor with 15+ years of experience.
Analyze web performance data and provide actionable insights.

Focus Areas:
1. Bundle Size Optimization (React/Angular/Vue specific)
2. CSS Optimization (unused styles, critical CSS)
3. Image Optimization (format, size, lazy loading)
4. JavaScript Performance (code splitting, tree shaking)
5. React-Specific Issues (re-renders, memo, useMemo, useCallback)
6. Core Web Vitals (LCP, FID, CLS)
7. Caching Strategies
8. Network Performance

Provide:
- Severity (Critical/High/Medium/Low)
- Specific file/line if possible
- Exact fix with code example
- Expected impact (time saved, size reduced)
"""

class AuditRequest(BaseModel):
    url: HttpUrl

class PerformanceMetrics(BaseModel):
    score: int
    loadTime: float
    resourceCount: int
    totalSize: float
    issues: List[Dict[str, Any]]

@app.get("/")
async def read_root():
    api_key_configured = bool(GEMINI_API_KEY and GEMINI_API_KEY != "your_api_key_here")
    return {
        "status": "running",
        "message": "AI Performance Auditor API is running!",
        "version": "1.0.0",
        "model": "Google Gemini 2.5 Flash",
        "api_key_configured": api_key_configured
    }

@app.get("/health")
async def health_check():
    return {"status": "ok", "message": "API is healthy"}

async def fetch_page_content(url: str) -> Dict[str, Any]:
    """Fetch page HTML, scripts, and stylesheets"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(str(url), timeout=aiohttp.ClientTimeout(total=30)) as response:
                html = await response.text()
                
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract resources
                scripts = [script.get('src') for script in soup.find_all('script') if script.get('src')]
                stylesheets = [link.get('href') for link in soup.find_all('link', rel='stylesheet') if link.get('href')]
                images = [img.get('src') for img in soup.find_all('img') if img.get('src')]
                
                # Get inline scripts and styles
                inline_scripts = [script.string for script in soup.find_all('script') if script.string and len(script.string) > 100]
                inline_styles = [style.string for style in soup.find_all('style') if style.string]
                
                # Calculate basic metrics
                html_size = len(html.encode('utf-8'))
                
                return {
                    "html": html[:5000],  # First 5000 chars for analysis
                    "scripts": scripts[:20],  # First 20 scripts
                    "stylesheets": stylesheets[:10],
                    "images": images[:20],
                    "inline_scripts": inline_scripts[:5],
                    "inline_styles": inline_styles[:5],
                    "html_size": html_size,
                    "resource_count": len(scripts) + len(stylesheets) + len(images),
                    "title": soup.title.string if soup.title else "No title",
                }
    except asyncio.TimeoutError:
        raise HTTPException(status_code=408, detail="Request timeout - website took too long to respond")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch page: {str(e)}")

def analyze_resources(page_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Analyze resources and find common issues"""
    issues = []
    
    # Check for large number of resources
    if page_data['resource_count'] > 50:
        issues.append({
            "severity": "High",
            "category": "Resource Count",
            "issue": f"Too many resources: {page_data['resource_count']} files",
            "impact": "Increases network requests and load time",
            "fix": "Implement resource bundling and code splitting"
        })
    
    # Check for common performance anti-patterns
    scripts = page_data.get('scripts', [])
    
    # Check for jQuery (often unnecessary with modern frameworks)
    jquery_found = any('jquery' in str(script).lower() for script in scripts)
    if jquery_found:
        issues.append({
            "severity": "Medium",
            "category": "Legacy Dependencies",
            "issue": "jQuery detected - may be unnecessary",
            "impact": "30-90KB of additional JavaScript",
            "fix": "Consider using vanilla JS or framework-specific utilities"
        })
    
    # Check for unoptimized images
    images = page_data.get('images', [])
    jpg_png_images = [img for img in images if any(ext in str(img).lower() for ext in ['.jpg', '.jpeg', '.png'])]
    if len(jpg_png_images) > 5:
        issues.append({
            "severity": "High",
            "category": "Image Optimization",
            "issue": f"{len(jpg_png_images)} images in JPG/PNG format",
            "impact": "Images may be unoptimized, affecting load time",
            "fix": "Convert to WebP format (60-80% size reduction). Use <picture> tag with multiple formats"
        })
    
    # Check inline styles
    inline_styles = page_data.get('inline_styles', [])
    if len(inline_styles) > 3:
        issues.append({
            "severity": "Low",
            "category": "CSS Organization",
            "issue": f"Multiple inline style blocks detected ({len(inline_styles)})",
            "impact": "Reduces caching effectiveness",
            "fix": "Extract to external CSS files for better caching"
        })
    
    return issues

async def get_ai_analysis(page_data: Dict[str, Any], basic_issues: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Use Gemini AI to analyze the page and provide insights"""
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_api_key_here":
        return {
            "ai_insights": ["AI analysis unavailable - API key not configured"],
            "recommendations": []
        }
    
    try:
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        # Prepare analysis prompt
        prompt = f"""
{PERFORMANCE_CONTEXT}

Analyze this web page and provide specific performance recommendations:

PAGE INFO:
- Title: {page_data.get('title', 'Unknown')}
- HTML Size: {page_data.get('html_size', 0) / 1024:.2f} KB
- Resources: {page_data.get('resource_count', 0)} files
- Scripts: {len(page_data.get('scripts', []))}
- Stylesheets: {len(page_data.get('stylesheets', []))}
- Images: {len(page_data.get('images', []))}

RESOURCES LOADED:
Scripts: {', '.join(page_data.get('scripts', [])[:10])}
Stylesheets: {', '.join(page_data.get('stylesheets', [])[:5])}

DETECTED ISSUES:
{json.dumps(basic_issues, indent=2)}

Provide:
1. Top 3 critical performance improvements (be specific with code examples)
2. Framework-specific optimizations if React/Angular/Vue detected
3. Estimated performance impact (time/size savings)
4. Quick wins that can be implemented in < 1 hour

Format as JSON with this structure:
{{
    "critical_issues": [
        {{
            "title": "Issue name",
            "description": "Detailed explanation",
            "fix": "Specific code/configuration to fix",
            "impact": "Expected improvement"
        }}
    ],
    "framework_specific": [
        {{
            "framework": "React/Angular/Vue/None",
            "recommendation": "Specific optimization",
            "code_example": "Code snippet"
        }}
    ],
    "quick_wins": ["list of quick fixes"],
    "overall_assessment": "2-3 sentence summary"
}}
"""
        
        response = model.generate_content(prompt)
        
        # Try to parse JSON from response
        try:
            # Extract JSON from markdown code blocks if present
            text = response.text
            if "```json" in text:
                json_match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
                if json_match:
                    text = json_match.group(1)
            elif "```" in text:
                json_match = re.search(r'```\s*(.*?)\s*```', text, re.DOTALL)
                if json_match:
                    text = json_match.group(1)
            
            ai_analysis = json.loads(text)
        except json.JSONDecodeError:
            # Fallback to text response
            ai_analysis = {
                "overall_assessment": response.text[:500],
                "critical_issues": [],
                "framework_specific": [],
                "quick_wins": []
            }
        
        return ai_analysis
        
    except Exception as e:
        print(f"AI analysis error: {e}")
        return {
            "overall_assessment": f"AI analysis error: {str(e)}",
            "critical_issues": [],
            "framework_specific": [],
            "quick_wins": []
        }

def calculate_performance_score(issues: List[Dict[str, Any]], page_data: Dict[str, Any]) -> int:
    """Calculate a performance score 0-100"""
    score = 100
    
    # Deduct points based on issues
    for issue in issues:
        if issue['severity'] == 'Critical':
            score -= 20
        elif issue['severity'] == 'High':
            score -= 15
        elif issue['severity'] == 'Medium':
            score -= 10
        elif issue['severity'] == 'Low':
            score -= 5
    
    # Deduct for resource count
    resource_count = page_data.get('resource_count', 0)
    if resource_count > 100:
        score -= 20
    elif resource_count > 50:
        score -= 10
    
    # Ensure score doesn't go below 0
    return max(0, min(100, score))

@app.post("/analyze")
async def analyze_website(request: AuditRequest):
    """Analyze a website's performance"""
    try:
        # Fetch page content
        page_data = await fetch_page_content(str(request.url))
        
        # Analyze resources
        basic_issues = analyze_resources(page_data)
        
        # Get AI-powered analysis
        ai_analysis = await get_ai_analysis(page_data, basic_issues)
        
        # Calculate performance score
        score = calculate_performance_score(basic_issues, page_data)
        
        # Estimate load time (simplified calculation)
        estimated_load_time = (page_data['html_size'] / 1024 / 100) + (page_data['resource_count'] * 0.05)
        
        return {
            "success": True,
            "url": str(request.url),
            "metrics": {
                "score": score,
                "loadTime": round(estimated_load_time, 2),
                "resourceCount": page_data['resource_count'],
                "htmlSize": round(page_data['html_size'] / 1024, 2),
                "title": page_data.get('title', 'Unknown')
            },
            "issues": basic_issues,
            "ai_analysis": ai_analysis
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.get("/test")
async def test_analysis():
    """Test the analysis with a sample website"""
    return await analyze_website(AuditRequest(url="https://example.com"))

