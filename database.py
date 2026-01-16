import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Any

class AnalysisDatabase:
    def __init__(self, db_path: str = "text_analysis.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Store analysis results
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    input_text TEXT NOT NULL,
                    sentiment_score REAL,
                    top_keywords TEXT,
                    word_count INTEGER,
                    char_count INTEGER,
                    analysis_mode TEXT,
                    gpt_suggestions TEXT,
                    gpt_improved_text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def save_analysis(self, 
                     input_text: str,
                     cpp_results: Dict[str, Any],
                     gpt_results: Dict[str, Any] = None) -> int:
        """Save analysis to database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO analyses 
                (input_text, sentiment_score, top_keywords, word_count, char_count,
                 analysis_mode, gpt_suggestions, gpt_improved_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                input_text,
                cpp_results.get('sentiment'),
                json.dumps(cpp_results.get('keywords', [])),
                cpp_results.get('word_count'),
                cpp_results.get('char_count', len(input_text)),
                cpp_results.get('mode', 'Unknown'),
                json.dumps(gpt_results.get('suggestions', [])) if gpt_results else None,
                gpt_results.get('improved_text') if gpt_results else None
            ))
            
            analysis_id = cursor.lastrowid
            conn.commit()
            return analysis_id
    
    def get_all_analyses(self) -> List[Dict]:
        """Get all analyses from database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM analyses 
                ORDER BY created_at DESC
            ''')
            
            rows = cursor.fetchall()
            results = []
            
            for row in rows:
                result = dict(row)
                # Parse JSON fields
                if result['top_keywords']:
                    try:
                        result['top_keywords'] = json.loads(result['top_keywords'])
                    except:
                        result['top_keywords'] = []
                
                if result['gpt_suggestions']:
                    try:
                        result['gpt_suggestions'] = json.loads(result['gpt_suggestions'])
                    except:
                        result['gpt_suggestions'] = []
                
                results.append(result)
            
            return results
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM analyses')
            total = cursor.fetchone()[0] or 0
            
            cursor.execute('SELECT AVG(sentiment_score) FROM analyses')
            avg_sentiment = cursor.fetchone()[0] or 0.0
            
            cursor.execute('SELECT COUNT(DISTINCT analysis_mode) FROM analyses')
            modes = cursor.fetchone()[0] or 1
            
            return {
                'total_analyses': total,
                'average_sentiment': round(float(avg_sentiment), 3),
                'analysis_modes_used': modes,
                'database_file': self.db_path,
                'timestamp': datetime.now().isoformat()
            }
