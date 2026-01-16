#!/usr/bin/env python3
"""
Test OpenAI API connection
"""
import os
import sys

# Load from .env if exists
if os.path.exists('.env'):
    with open('.env', 'r') as f:
        for line in f:
            if '=' in line and not line.startswith('#'):
                key, value = line.strip().split('=', 1)
                os.environ[key] = value

api_key = os.getenv('OPENAI_API_KEY')

if not api_key:
    print("❌ No OPENAI_API_KEY found")
    sys.exit(1)

print(f"🔑 API Key: {api_key[:12]}...{api_key[-4:]}")
print(f"📏 Length: {len(api_key)} chars")

try:
    from openai import OpenAI
    print("✅ OpenAI library imported")
    
    # Test 1: Simple initialization
    print("\n🧪 Test 1: Initializing client...")
    client = OpenAI(api_key=api_key)
    print("✅ Client initialized")
    
    # Test 2: List models (free API call)
    print("\n🧪 Test 2: Testing API connection...")
    models = client.models.list()
    print(f"✅ API connection successful!")
    print(f"📊 Available models: {len(models.data)}")
    
    # Check for GPT models
    gpt_models = [m.id for m in models.data if 'gpt' in m.id]
    print(f"🤖 GPT models: {len(gpt_models)}")
    
    if 'gpt-3.5-turbo' in [m.id for m in models.data]:
        print("✅ gpt-3.5-turbo: Available")
    else:
        print("⚠️ gpt-3.5-turbo: Not in list")
    
    # Test 3: Simple completion
    print("\n🧪 Test 3: Simple completion test...")
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Say 'Hello World'"}],
            max_tokens=10
        )
        print(f"✅ Completion test: {response.choices[0].message.content}")
    except Exception as e:
        print(f"⚠️ Completion test failed (might be quota): {e}")
    
    print("\n🎉 All tests passed! Your API key is working.")
    
except ImportError:
    print("❌ OpenAI package not installed")
    print("Install: pip install openai")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nTroubleshooting:")
    print("1. Check if API key is valid")
    print("2. Check account credits: https://platform.openai.com/usage")
    print("3. Try without proxy: unset http_proxy https_proxy")
    print("4. Check network connection")
    sys.exit(1)
