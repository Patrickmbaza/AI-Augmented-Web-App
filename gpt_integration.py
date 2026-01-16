import os
import json
from typing import Dict, Any
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GPTEnhancer:
    def __init__(self, api_key: str = None, use_mock: bool = False):
        self.use_mock = use_mock
        self.api_available = False
        
        # Get API key from parameter, environment, or .env file
        api_key = api_key or os.getenv('OPENAI_API_KEY')
        
        if not api_key:
            logger.warning("⚠️ No OpenAI API key found. Using mock GPT responses.")
            logger.info("   Set with: export OPENAI_API_KEY='your-key-here'")
            logger.info("   Or create a .env file with OPENAI_API_KEY=your-key-here")
            self.api_available = False
            return
        
        if use_mock:
            logger.info("ℹ️ Mock mode requested, using mock GPT responses")
            self.api_available = False
            return
        
        try:
            from openai import OpenAI
            
            # Clean up any proxy environment variables that might cause issues
            proxy_vars = ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']
            original_proxies = {}
            for var in proxy_vars:
                if var in os.environ:
                    original_proxies[var] = os.environ[var]
                    del os.environ[var]
            
            try:
                # Initialize without any proxy arguments
                self.client = OpenAI(api_key=api_key)
                
                # Test the connection with a simple request
                test_response = self.client.models.list()
                self.api_available = True
                
                # Get model name if available
                model_name = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
                logger.info(f"✅ OpenAI API initialized successfully")
                logger.info(f"   Model: {model_name}")
                logger.info(f"   API key: {api_key[:8]}...{api_key[-4:]}")
                
            except Exception as e:
                logger.error(f"❌ OpenAI API initialization failed: {e}")
                logger.info("⚠️ Trying with proxy support...")
                
                # Try with explicit empty proxy configuration
                try:
                    self.client = OpenAI(
                        api_key=api_key,
                        http_client=None  # Explicitly no custom HTTP client
                    )
                    
                    # Test again
                    test_response = self.client.models.list()
                    self.api_available = True
                    logger.info("✅ OpenAI API initialized with proxy workaround")
                    
                except Exception as e2:
                    logger.error(f"❌ OpenAI API failed with proxy workaround: {e2}")
                    self.api_available = False
                    
            finally:
                # Restore original proxy environment variables
                for var, value in original_proxies.items():
                    os.environ[var] = value
                    
        except ImportError:
            logger.error("❌ OpenAI package not installed. Run: pip install openai")
            self.api_available = False
        except Exception as e:
            logger.error(f"❌ Unexpected error in GPT initialization: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            self.api_available = False
        
        if not self.api_available:
            logger.info("⚠️ Falling back to mock GPT responses")
    
    def get_enhancements(self, text: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Get GPT enhancement suggestions"""
        if self.api_available and not self.use_mock:
            try:
                return self._get_real_gpt_suggestions(text, analysis)
            except Exception as e:
                logger.error(f"❌ GPT API call failed: {e}")
                logger.info("⚠️ Falling back to mock suggestions")
                return self._get_mock_suggestions(text, analysis)
        else:
            return self._get_mock_suggestions(text, analysis)
    
    def _get_real_gpt_suggestions(self, text: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Get real suggestions from OpenAI"""
        try:
            # Get configuration from environment or use defaults
            model = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
            max_tokens = int(os.getenv('OPENAI_MAX_TOKENS', '300'))
            temperature = float(os.getenv('OPENAI_TEMPERATURE', '0.7'))
            
            sentiment = analysis.get('sentiment', 0)
            word_count = analysis.get('word_count', 0)
            keywords = analysis.get('keywords', [])
            
            # Prepare keywords for prompt
            keyword_str = ""
            if keywords and len(keywords) > 0:
                top_keywords = [kw[0] for kw in keywords[:3]]
                keyword_str = f", ".join(top_keywords)
            
            prompt = f"""
            Analyze the following text and provide specific, actionable enhancement suggestions:
            
            TEXT TO ANALYZE:
            "{text}"
            
            CURRENT ANALYSIS:
            - Overall Sentiment: {sentiment:.2f} (range: -1.0 very negative to +1.0 very positive)
            - Word Count: {word_count}
            - Key Themes: {keyword_str if keyword_str else "Not detected"}
            
            Please provide:
            1. THREE specific, actionable suggestions to improve this text
            2. An improved version of the text (rewrite it with your suggestions applied)
            3. A brief explanation of the key changes made
            
            FORMAT YOUR RESPONSE AS VALID JSON with these exact keys:
            {{
                "suggestions": ["suggestion 1", "suggestion 2", "suggestion 3"],
                "improved_text": "The improved text goes here...",
                "explanation": "Brief explanation of changes"
            }}
            
            Important:
            - Keep suggestions practical and specific
            - The improved text should be similar in length to the original
            - Focus on clarity, impact, and readability
            - Return ONLY the JSON object, no additional text
            """
            
            logger.info(f"🤖 Calling OpenAI API with model: {model}")
            logger.info(f"   Text length: {len(text)} chars, {word_count} words")
            logger.info(f"   Parameters: max_tokens={max_tokens}, temperature={temperature}")
            
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a professional writing assistant and editor. Provide concise, actionable feedback."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            content = response.choices[0].message.content
            
            # Parse JSON response
            try:
                # Extract JSON from response (in case there's extra text)
                import re
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    result = json.loads(json_str)
                else:
                    # Try to parse the entire content as JSON
                    result = json.loads(content)
                
                # Validate response structure
                required_keys = ["suggestions", "improved_text", "explanation"]
                if all(key in result for key in required_keys):
                    logger.info(f"✅ GPT API call successful")
                    logger.info(f"   Suggestions: {len(result['suggestions'])}")
                    logger.info(f"   Improved text length: {len(result['improved_text'])} chars")
                    return result
                else:
                    logger.warning("⚠️ GPT response missing required keys, using mock")
                    return self._get_mock_suggestions(text, analysis)
                    
            except json.JSONDecodeError as e:
                logger.error(f"❌ Failed to parse GPT JSON response: {e}")
                logger.info(f"Response content: {content[:200]}...")
                return self._get_mock_suggestions(text, analysis)
                
        except Exception as e:
            logger.error(f"❌ GPT API error: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return self._get_mock_suggestions(text, analysis)
    
    def _get_mock_suggestions(self, text: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Mock GPT suggestions for demo/fallback"""
        sentiment = analysis.get('sentiment', 0)
        word_count = analysis.get('word_count', 0)
        
        suggestions = [
            "Consider using more active voice to increase engagement.",
            "Add specific examples or data to strengthen your arguments.",
            "Vary sentence length and structure for better rhythm and flow."
        ]
        
        if sentiment < -0.3:
            suggestions.append("Try to maintain a more neutral or positive tone for wider appeal.")
        elif sentiment > 0.5:
            suggestions.append("The enthusiastic tone is effective for engaging readers.")
        
        if word_count < 20:
            suggestions.append("Consider adding more details or examples to enrich the content.")
        elif word_count > 100:
            suggestions.append("The text is lengthy. Consider breaking it into shorter paragraphs.")
        
        # Create improved text
        words = text.split()
        if len(words) > 15:
            improved = ' '.join(words[:10]) + "... [text optimized for clarity and impact]"
        else:
            improved = text + " [Enhanced with more descriptive language and improved structure]"
        
        return {
            "suggestions": suggestions[:3],
            "improved_text": improved,
            "explanation": f"Based on sentiment score of {sentiment:.2f} (range: -1 to 1) and {word_count} words."
        }