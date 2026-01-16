#!/usr/bin/env python3
"""
AI Text Analyzer API - Complete working version
FastAPI + C++ (Pybind11) + GPT + SQLite
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
import sqlite3
import json
import time
from datetime import datetime
import os
import uvicorn

print("🚀 Starting AI Text Analyzer API...")
print("="*50)

# ================================================
# NEW: Load environment variables from .env file
# ================================================
def load_env_file(env_path=".env"):
    """Load environment variables from .env file"""
    if os.path.exists(env_path):
        print(f"📁 Loading environment from {env_path}")
        try:
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    # Skip empty lines and comments
                    if not line or line.startswith('#'):
                        continue
                    
                    # Split key and value (handle values with = signs)
                    if '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        # Remove quotes if present
                        if (value.startswith('"') and value.endswith('"')) or \
                           (value.startswith("'") and value.endswith("'")):
                            value = value[1:-1]
                        
                        # Only set if not already in environment
                        if key and key not in os.environ:
                            os.environ[key] = value
                            # Don't print full API key for security
                            if key == 'OPENAI_API_KEY':
                                masked_value = f"{value[:12]}...{value[-4:]}" if len(value) > 16 else "***"
                                print(f"   Loaded: {key}={masked_value}")
                            else:
                                print(f"   Loaded: {key}={value}")
        except Exception as e:
            print(f"⚠️ Warning: Failed to load .env file: {e}")
    else:
        print(f"ℹ️ No .env file found at {env_path}")

# Load .env file if it exists
load_env_file()

# ================================================
# Import our modules
# ================================================
try:
    from cpp_analyzer import CppTextAnalyzer
    analyzer = CppTextAnalyzer()
    print(f"✅ Text Analyzer: {analyzer.mode}")
except Exception as e:
    print(f"❌ Text Analyzer failed: {e}")
    exit(1)

try:
    from database import AnalysisDatabase
    database = AnalysisDatabase()
    print("✅ Database initialized")
except Exception as e:
    print(f"❌ Database failed: {e}")
    exit(1)

# ================================================
# UPDATED: GPT Integration with better error handling and .env support
# ================================================
try:
    from gpt_integration import GPTEnhancer
    
    # Get API key from environment (loaded from .env or system)
    api_key = os.getenv('OPENAI_API_KEY')
    
    if api_key:
        # Validate API key format
        if api_key.startswith('sk-') and len(api_key) > 20:
            masked_key = f"{api_key[:12]}...{api_key[-4:]}"
            print(f"✅ OpenAI API key found: {masked_key}")
            print("🤖 Initializing real GPT API...")
            
            # Try to initialize real GPT API
            gpt = GPTEnhancer(api_key=api_key, use_mock=False)
            
            # Check if API is actually available
            if hasattr(gpt, 'api_available') and gpt.api_available:
                print("✅ Real GPT API initialized successfully")
                
                # Show model info if available
                if hasattr(gpt, 'model_info'):
                    print(f"   Model: {gpt.model_info}")
                    
            else:
                print("⚠️ GPT API initialization failed, falling back to mock mode")
                print("   This might be due to:")
                print("   1. Invalid API key")
                print("   2. No credits on OpenAI account")
                print("   3. Network issues")
                print("   4. API service downtime")
                gpt = GPTEnhancer(use_mock=True)
                
        else:
            print("⚠️ Invalid API key format, using mock GPT")
            print("   API key should start with 'sk-' and be >20 characters")
            print(f"   Your key: {api_key[:20]}..." if len(api_key) > 20 else f"   Your key: {api_key}")
            gpt = GPTEnhancer(use_mock=True)
            
    else:
        print("⚠️ No OpenAI API key found. Using mock GPT responses.")
        print("   Options to enable real GPT:")
        print("   1. Create a .env file with: OPENAI_API_KEY=your-key-here")
        print("   2. Or set environment variable: export OPENAI_API_KEY='your-key-here'")
        print("   3. Get a free key from: https://platform.openai.com/api-keys")
        print("   4. Add to .env file format:")
        print("      OPENAI_API_KEY=sk-your-actual-key-here")
        print("      # Optional settings:")
        print("      # OPENAI_MODEL=gpt-3.5-turbo")
        print("      # OPENAI_MAX_TOKENS=300")
        print("      # OPENAI_TEMPERATURE=0.7")
        gpt = GPTEnhancer(use_mock=True)
        
except ImportError as e:
    print(f"❌ GPT Integration failed - missing dependency: {e}")
    print("   Install with: pip install openai>=1.3.0")
    
    # Create a simple mock fallback
    class SimpleGPT:
        def get_enhancements(self, text, analysis):
            return {
                "suggestions": ["GPT unavailable - install openai package"],
                "improved_text": text,
                "explanation": "Install: pip install openai"
            }
    gpt = SimpleGPT()
    
except Exception as e:
    print(f"❌ GPT Integration failed: {e}")
    print("⚠️ Using simple mock fallback")
    
    # Create a simple mock fallback
    class SimpleGPT:
        def get_enhancements(self, text, analysis):
            return {
                "suggestions": ["GPT service unavailable - check configuration"],
                "improved_text": text,
                "explanation": "GPT service not available"
            }
    gpt = SimpleGPT()

print("="*50)
print("✅ All components initialized!")
print(f"📊 Analyzer mode: {analyzer.mode}")
print(f"🤖 GPT mode: {'Real API' if hasattr(gpt, 'api_available') and gpt.api_available else 'Mock'}")
print(f"\n📊 Open http://localhost:8000 in your browser")

# ================================================
# Initialize FastAPI
# ================================================
app = FastAPI(
    title="AI Text Analyzer API",
    description="Text analysis with C++ NLP, GPT enhancements, and SQLite storage",
    version="1.0.0"
)

# Request models
class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, example="AI is amazing!")
    include_gpt: bool = Field(True)

class StoreRequest(BaseModel):
    text: str
    cpp_results: dict
    gpt_results: dict = None

# ========== API Endpoints ==========
@app.get("/")
async def home():
    """Demo interface"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Text Analyzer API Demo</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }
            .container { display: flex; gap: 20px; margin-top: 20px; }
            .panel { background: #f5f5f5; padding: 25px; border-radius: 10px; flex: 1; }
            h1 { color: #333; text-align: center; }
            h2 { color: #555; border-bottom: 2px solid #eee; padding-bottom: 10px; }
            textarea { width: 100%; height: 150px; padding: 15px; border: 1px solid #ddd; border-radius: 5px; font-size: 16px; }
            button { background: #4CAF50; color: white; border: none; padding: 12px 24px; 
                    border-radius: 5px; cursor: pointer; font-size: 16px; margin: 10px 0; }
            button:hover { background: #45a049; }
            pre { background: white; padding: 15px; border-radius: 5px; overflow: auto; }
            .result { background: white; padding: 15px; border-radius: 5px; margin: 15px 0; }
            .keyword { background: #e3f2fd; padding: 5px 10px; margin: 3px; border-radius: 15px; font-size: 14px; display: inline-block; }
            .suggestion { background: #e8f5e9; padding: 10px; margin: 8px 0; border-left: 4px solid #4CAF50; border-radius: 3px; }
            .status-badge { display: inline-block; padding: 3px 8px; border-radius: 12px; font-size: 12px; margin-left: 10px; }
            .status-real { background: #4CAF50; color: white; }
            .status-mock { background: #ff9800; color: white; }
        </style>
    </head>
    <body>
        <h1>🤖 AI Text Analyzer API Demo</h1>
        <p style="text-align: center; color: #666;">FastAPI + C++ (Pybind11) + GPT + SQLite</p>
        
        <div class="container">
            <div class="panel">
                <h2>🔍 Analyze Text</h2>
                <textarea id="inputText">Artificial intelligence is transforming technology with amazing capabilities! Machine learning models can understand human language and solve complex problems efficiently.</textarea>
                <br>
                <label><input type="checkbox" id="includeGPT" checked> Include GPT Enhancement Suggestions</label>
                <br><br>
                <button onclick="analyze()">🚀 Analyze Text</button>
                
                <h2>📋 Recent Analyses</h2>
                <div id="recent">Loading...</div>
            </div>
            
            <div class="panel">
                <h2>📊 Results</h2>
                <div id="results">
                    <p>Submit text to see analysis results here.</p>
                    <p>Current mode: 
                        <span id="currentMode">Unknown</span>
                        <span id="gptStatusBadge" class="status-badge status-mock">Mock GPT</span>
                    </p>
                </div>
                
                <h2>🗄️ Database Contents</h2>
                <button onclick="showDatabase()">Show Database Contents</button>
                <pre id="databaseContents"></pre>
            </div>
        </div>
        
        <script>
            async function analyze() {
                const text = document.getElementById('inputText').value;
                const includeGPT = document.getElementById('includeGPT').checked;
                
                if (!text.trim()) {
                    alert('Please enter some text to analyze');
                    return;
                }
                
                const response = await fetch('/analyze', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({text: text, include_gpt: includeGPT})
                });
                
                if (!response.ok) {
                    const error = await response.text();
                    alert('Analysis failed: ' + error);
                    return;
                }
                
                const data = await response.json();
                displayResults(data);
                loadRecent();
            }
            
            function displayResults(data) {
                const cpp = data.cpp_results;
                const gpt = data.gpt_results;
                
                document.getElementById('currentMode').textContent = cpp.mode;
                
                let html = `<div class="result">
                    <h3>✅ Analysis Complete</h3>
                    <p><strong>Analysis ID:</strong> #${data.analysis_id}</p>
                    <p><strong>Processing Time:</strong> ${data.processing_time_ms}ms</p>
                    <p><strong>Mode:</strong> ${cpp.mode}</p>
                    
                    <h4>C++ Analysis Results:</h4>
                    <p><strong>Sentiment Score:</strong> ${cpp.sentiment.toFixed(3)} (range: -1 to 1)</p>
                    <p><strong>Word Count:</strong> ${cpp.word_count}</p>
                    <p><strong>Character Count:</strong> ${cpp.char_count || 'N/A'}</p>
                    
                    <p><strong>Top Keywords:</strong><br>`;
                
                if (cpp.keywords && cpp.keywords.length > 0) {
                    cpp.keywords.forEach(kw => {
                        html += `<span class="keyword">${kw[0]} (${kw[1].toFixed(1)}%)</span> `;
                    });
                } else {
                    html += 'No keywords found';
                }
                
                html += `</p>`;
                
                if (gpt) {
                    html += `<h4>💡 GPT Enhancement Suggestions:</h4>
                            <p><strong>Explanation:</strong> ${gpt.explanation || 'No explanation provided'}</p>`;
                    
                    if (gpt.suggestions && gpt.suggestions.length > 0) {
                        html += `<div><strong>Suggestions:</strong>`;
                        gpt.suggestions.forEach(s => {
                            html += `<div class="suggestion">${s}</div>`;
                        });
                        html += `</div>`;
                    }
                    
                    html += `<p><strong>Improved Text:</strong> ${gpt.improved_text || 'No improved text available'}</p>`;
                }
                
                html += `</div>`;
                document.getElementById('results').innerHTML = html;
            }
            
            async function loadRecent() {
                try {
                    const response = await fetch('/analyses/recent');
                    const data = await response.json();
                    
                    let html = '<ul>';
                    data.analyses.slice(0, 5).forEach(a => {
                        const preview = a.input_text.substring(0, 60) + (a.input_text.length > 60 ? '...' : '');
                        const sentiment = a.sentiment_score ? a.sentiment_score.toFixed(3) : '0.000';
                        const mode = a.analysis_mode || 'Unknown';
                        
                        html += `<li style="margin: 10px 0; padding: 10px; background: #f9f9f9; border-radius: 5px;">
                                <strong>#${a.id}</strong> (${mode})<br>
                                <small>${preview}</small><br>
                                <small>Sentiment: ${sentiment} | ${new Date(a.created_at).toLocaleTimeString()}</small>
                            </li>`;
                    });
                    html += '</ul>';
                    
                    document.getElementById('recent').innerHTML = html;
                } catch (e) {
                    console.error('Failed to load recent analyses:', e);
                    document.getElementById('recent').innerHTML = '<p>Error loading recent analyses</p>';
                }
            }
            
            async function showDatabase() {
                try {
                    const response = await fetch('/database');
                    const data = await response.json();
                    document.getElementById('databaseContents').textContent = JSON.stringify(data, null, 2);
                } catch (e) {
                    document.getElementById('databaseContents').textContent = 'Error loading database: ' + e.message;
                }
            }
            
            // Load initial data
            loadRecent();
            
            // Get current mode and GPT status
            fetch('/health')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('currentMode').textContent = data.cpp_mode || 'Unknown';
                    
                    // Update GPT status badge
                    const gptStatusBadge = document.getElementById('gptStatusBadge');
                    if (data.gpt_mode === 'real') {
                        gptStatusBadge.textContent = 'Real GPT';
                        gptStatusBadge.className = 'status-badge status-real';
                    } else {
                        gptStatusBadge.textContent = 'Mock GPT';
                        gptStatusBadge.className = 'status-badge status-mock';
                    }
                });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.post("/analyze")
async def analyze_text(request: AnalyzeRequest):
    """Main analysis endpoint"""
    start_time = time.time()
    
    try:
        # C++ analysis
        cpp_results = analyzer.analyze(request.text)
        
        # GPT enhancements
        gpt_results = None
        if request.include_gpt:
            gpt_results = gpt.get_enhancements(request.text, cpp_results)
        
        # Store in database
        analysis_id = database.save_analysis(
            input_text=request.text,
            cpp_results=cpp_results,
            gpt_results=gpt_results
        )
        
        processing_time = (time.time() - start_time) * 1000
        
        return {
            "analysis_id": analysis_id,
            "cpp_results": cpp_results,
            "gpt_results": gpt_results,
            "processing_time_ms": round(processing_time, 2),
            "created_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/store")
async def store_analysis(request: StoreRequest):
    """Store analysis results"""
    try:
        analysis_id = database.save_analysis(
            input_text=request.text,
            cpp_results=request.cpp_results,
            gpt_results=request.gpt_results
        )
        return {"message": "Stored successfully", "analysis_id": analysis_id}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/analyses/recent")
async def get_recent_analyses():
    """Get recent analyses"""
    try:
        analyses = database.get_all_analyses()
        return {"analyses": analyses[:10]}
    except Exception as e:
        raise HTTPException(500, f"Failed to get analyses: {str(e)}")

@app.get("/database")
async def get_database_contents():
    """Get all database contents"""
    try:
        analyses = database.get_all_analyses()
        return {
            "database": "text_analysis.db",
            "total_entries": len(analyses),
            "analyses": analyses,
            "stats": database.get_stats()
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to get database: {str(e)}")

@app.get("/stats")
async def get_statistics():
    """Get database statistics"""
    return database.get_stats()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    gpt_mode = "unknown"
    if hasattr(gpt, 'api_available'):
        gpt_mode = "real" if gpt.api_available else "mock"
    elif hasattr(gpt, '__class__') and gpt.__class__.__name__ == 'SimpleGPT':
        gpt_mode = "fallback"
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "cpp_mode": analyzer.mode,
        "gpt_mode": gpt_mode,
        "openai_key_configured": "OPENAI_API_KEY" in os.environ,
        "components": {
            "cpp_analyzer": "available",
            "database": "available",
            "gpt_integration": "available"
        }
    }

if __name__ == "__main__":
    print("\n📚 API Documentation: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/health")
    print("="*50)
    
    # Get port from environment or use default
    port = int(os.getenv('APP_PORT', 8000))
    host = os.getenv('APP_HOST', '0.0.0.0')
    
    uvicorn.run(app, host=host, port=port)