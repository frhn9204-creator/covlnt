import urllib.request, ssl, re

ctx = ssl.create_default_context()

# Fetch dashboard HTML to look for API base URL references
try:
    req = urllib.request.Request('https://agentrouter.org/console/token', headers={'Accept': 'text/html'})
    with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
        html = r.read().decode(errors='ignore')
        print("=== HTML length:", len(html))
        # Look for API base URL references
        for m in re.finditer(r'https?://[^"\'\s<>]+', html):
            url = m.group(0)
            if 'agentrouter' in url or 'api' in url.lower():
                print('URL:', url[:200])
        # Look for /v1 or /api path references
        for m in re.finditer(r'/v[0-9]/[a-zA-Z_/]+', html):
            print('PATH:', m.group(0)[:100])
        # Look for baseURL or apiUrl references
        for m in re.finditer(r'(baseURL|apiUrl|API_URL|baseUrl|base_url)[^;,}]*', html, re.IGNORECASE):
            print('CONFIG:', m.group(0)[:200])
except Exception as e:
    print('DASHBOARD ERROR:', e)
