import urllib.request, ssl, re

key = 'sk-XTRteDG11iXSK77lUqg6nL6gvMJOLDTwfFTRQM7bXARLIAQs'
ctx = ssl.create_default_context()

# Test key against models endpoint
endpoints = [
    'https://agentrouter.org/v1/models',
    'https://agentrouter.org/openai/v1/models',
    'https://agentrouter.org/llm/v1/models',
    'https://agentrouter.org/proxy/v1/models',
]

for url in endpoints:
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + key, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
            print(f'{url} -> {r.status} OK: {r.read().decode()[:300]}')
    except urllib.error.HTTPError as e:
        print(f'{url} -> {e.code}: {e.read().decode()[:200]}')
    except Exception as e:
        print(f'{url} -> ERROR: {e}')

print('---')
# Try fetching dashboard HTML to look for API base URL
try:
    req = urllib.request.Request('https://agentrouter.org/console/token', headers={'Accept': 'text/html'})
    with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
        html = r.read().decode(errors='ignore')
        for m in re.finditer(r'https?://[^"\'\s<>]+', html):
            print(m.group(0)[:200])
        for m in re.finditer(r'/v[0-9]/[a-zA-Z_/]+', html):
            print('PATH:', m.group(0)[:100])
except Exception as e:
    print('DASHBOARD ERROR:', e)
