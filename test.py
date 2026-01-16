#!/usr/bin/env python3
"""
Test the AI Text Analyzer API
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("🧪 Testing AI Text Analyzer API Components...")
print("="*50)

# Test 1: C++ analyzer
print("\n1. Testing Text Analyzer...")
try:
    from cpp_analyzer import CppTextAnalyzer
    analyzer = CppTextAnalyzer()
    print(f"✅ Analyzer initialized in {analyzer.mode} mode")
    
    test_text = "Artificial intelligence is amazing and wonderful for solving complex problems!"
    result = analyzer.analyze(test_text)
    print(f"✅ Analysis successful")
    print(f"   Mode: {result['mode']}")
    print(f"   Sentiment: {result['sentiment']:.3f}")
    print(f"   Word count: {result['word_count']}")
    if result['keywords']:
        print(f"   Top keyword: {result['keywords'][0][0]} ({result['keywords'][0][1]:.1f}%)")
except Exception as e:
    print(f"❌ Analyzer failed: {e}")

# Test 2: Database
print("\n2. Testing Database...")
try:
    from database import AnalysisDatabase
    db = AnalysisDatabase()
    print("✅ Database initialized")
    
    # Save a test analysis
    if 'result' in locals():
        analysis_id = db.save_analysis("Database test", result)
        print(f"✅ Saved analysis with ID: {analysis_id}")
    
    # Retrieve
    analyses = db.get_all_analyses()
    print(f"✅ Retrieved {len(analyses)} analyses")
except Exception as e:
    print(f"❌ Database failed: {e}")

# Test 3: GPT
print("\n3. Testing GPT Integration...")
try:
    from gpt_integration import GPTEnhancer
    
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        print(f"✅ OpenAI API key found")
        gpt = GPTEnhancer(api_key=api_key, use_mock=False)
    else:
        print("ℹ️ No API key, using mock")
        gpt = GPTEnhancer(use_mock=True)
    
    test_analysis = {"sentiment": 0.5, "word_count": 10}
    suggestions = gpt.get_enhancements("Test text for GPT analysis", test_analysis)
    print(f"✅ GPT suggestions generated: {len(suggestions.get('suggestions', []))} suggestions")
except Exception as e:
    print(f"❌ GPT failed: {e}")

print("\n" + "="*50)
print("✅ All tests completed!")
print("\nTo run the API:")
print("1. Install dependencies: pip install -r requirements.txt")
print("2. Compile C++: ./compile.sh")
print("3. Run: python3 main.py")
print("4. Open: http://localhost:8000")
