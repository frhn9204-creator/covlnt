import os
import json
import requests
import sys
from dotenv import load_dotenv

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

load_dotenv()

endpoint = os.getenv('LLM_ENDPOINT')
model = os.getenv('LLM_MODEL')
key = os.getenv('LLM_API_KEY')

print('LLM_ENDPOINT:', endpoint)
print('LLM_MODEL:', model)
print('LLM_API_KEY length:', len(key))
print('LLM_API_KEY first 6 chars:', key[:6] + '...' + str(len(key)))
print('LLM_API_KEY contains spaces:', ' ' in key)
print('LLM_API_KEY contains quotes:', '"' in key or "'" in key)
print('LLM_API_KEY contains non-ASCII:', any(ord(c) > 127 for c in key))

# Step 3: Test models endpoint
print('\n--- Testing Models Endpoint ---')
try:
    headers = {'Authorization': f'Bearer {key}'}
    response = requests.get(f'{endpoint}/models', headers=headers)
    print('Status code:', response.status_code)
    if response.status_code == 200:
        models_data = response.json()
        print('Response summary:', f"Found {len(models_data.get('data', []))} available models")
        if 'data' in models_data and len(models_data['data']) > 0:
            print('First model:', models_data['data'][0].get('id', 'Unknown'))
            print('Last model:', models_data['data'][-1].get('id', 'Unknown'))
    else:
        print('Response:', response.text[:200])
except Exception as e:
    print('Error:', str(e))

# Step 4: Test chat completions
print('\n--- Testing Chat Completions ---')
try:
    headers = {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
    data = {
        'model': model.replace('openai/', '') if model.startswith('openai/') else model,
        'messages': [{'role': 'user', 'content': 'say ok'}],
        'max_tokens': 5
    }
    response = requests.post(f'{endpoint}/chat/completions', headers=headers, json=data)
    print('Status code:', response.status_code)
    if response.status_code == 200:
        chat_data = response.json()
        reply = chat_data.get('choices', [{}])[0].get('message', {}).get('content', 'No reply')
        print('Reply text:', reply.encode('utf-8', errors='replace').decode('utf-8'))
    else:
        print('Error response:', response.text[:500])
except Exception as e:
    print('Error:', str(e))