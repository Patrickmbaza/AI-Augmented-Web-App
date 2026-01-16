"""
Python wrapper for C++ Text Analyzer
Maintains original naming convention
"""
import sys
import os

# Try to load the compiled C++ module
try:
    import _cpp_native as cpp_native
    CPP_AVAILABLE = True
    print("✅ C++ module loaded: _cpp_native")
except ImportError as e:
    CPP_AVAILABLE = False
    print(f"⚠️ C++ module not found: {e}")
    print("⚠️ Using Python implementation")

class CppTextAnalyzer:
    def __init__(self):
        if CPP_AVAILABLE:
            try:
                self.analyzer = cpp_native.TextAnalyzer()
                self.mode = "C++"
                print("✅ C++ TextAnalyzer initialized")
            except Exception as e:
                print(f"⚠️ C++ module error: {e}")
                self.analyzer = PythonTextAnalyzer()
                self.mode = "Python (C++ failed)"
        else:
            self.analyzer = PythonTextAnalyzer()
            self.mode = "Python"
        
        print(f"📊 TextAnalyzer mode: {self.mode}")
    
    def analyze(self, text: str):
        """Main analysis function"""
        if not text.strip():
            return {
                "sentiment": 0.0,
                "keywords": [],
                "word_count": 0,
                "char_count": 0,
                "mode": self.mode
            }
        
        try:
            # Get sentiment from analyzer
            sentiment = float(self.analyzer.analyze_sentiment(text))
            
            # Get word count
            word_count = int(self.analyzer.word_count(text))
            
            # Get keywords (try C++ first, then Python)
            keywords = self.get_top_keywords(text)
            
            # Get char count if available
            char_count = len(text)
            if hasattr(self.analyzer, 'char_count'):
                char_count = int(self.analyzer.char_count(text))
            
            return {
                "sentiment": sentiment,
                "keywords": keywords,
                "word_count": word_count,
                "char_count": char_count,
                "mode": self.mode
            }
            
        except Exception as e:
            print(f"⚠️ Analysis error: {e}")
            # Fallback to Python
            return self._python_analyze(text)
    
    def get_top_keywords(self, text: str, n: int = 5):
        """Get top keywords - try C++ first, then Python"""
        if CPP_AVAILABLE and hasattr(self.analyzer, 'get_top_keywords'):
            try:
                cpp_keywords = self.analyzer.get_top_keywords(text, n)
                # Convert to Python types
                return [(str(k), float(v)) for k, v in cpp_keywords]
            except Exception as e:
                print(f"⚠️ C++ keywords failed: {e}")
        
        # Use Python implementation
        return PythonTextAnalyzer().get_top_keywords(text, n)
    
    def _python_analyze(self, text: str):
        """Python fallback analysis"""
        fallback = PythonTextAnalyzer()
        return {
            "sentiment": float(fallback.analyze_sentiment(text)),
            "keywords": fallback.get_top_keywords(text),
            "word_count": fallback.word_count(text),
            "char_count": len(text),
            "mode": "Python (fallback)"
        }

class PythonTextAnalyzer:
    """Python implementation (used as fallback or for keywords)"""
    
    def analyze_sentiment(self, text: str) -> float:
        import re
        positive = {"good", "great", "excellent", "happy", "positive",
                   "wonderful", "awesome", "best", "love", "like", "amazing"}
        negative = {"bad", "terrible", "awful", "sad", "negative",
                   "worst", "hate", "dislike", "poor", "horrible"}
        
        words = re.findall(r'\b\w+\b', text.lower())
        if not words:
            return 0.0
        
        pos = sum(1 for w in words if w in positive)
        neg = sum(1 for w in words if w in negative)
        
        score = (pos - neg) / len(words)
        return max(-1.0, min(1.0, score))
    
    def get_top_keywords(self, text: str, n: int = 5):
        import re
        from collections import Counter
        
        words = re.findall(r'\b\w+\b', text.lower())
        if not words:
            return []
        
        counter = Counter(words)
        total = len(words)
        return [(w, (c/total)*100) for w, c in counter.most_common(n)]
    
    def word_count(self, text: str) -> int:
        return len(text.split())

# Test the module
if __name__ == "__main__":
    analyzer = CppTextAnalyzer()
    test_text = "Artificial intelligence is amazing and wonderful for solving problems!"
    result = analyzer.analyze(test_text)
    print(f"\nTest Analysis:")
    print(f"Mode: {result['mode']}")
    print(f"Sentiment: {result['sentiment']:.3f}")
    print(f"Word count: {result['word_count']}")
    print(f"Character count: {result['char_count']}")
    print(f"Top keywords: {result['keywords'][:3]}")
