import json, urllib.request

token = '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'
page_id = '437f4e2a-43c5-801d-ae7e-e011937ba66e'

payload = {
  'parent': {'type': 'page_id', 'page_id': page_id},
  'title': [{'type': 'text', 'text': {'content': 'Events Database'}}],
  'properties': {
    'Event Name': {'title': {}},
    'Date': {'date': {}}
  }
}

req = urllib.request.Request(
    'https://api.notion.com/v1/databases',
    data=json.dumps(payload).encode(),
    headers={
        'Authorization': 'Bearer ' + token,
        'Notion-Version': '2026-03-11',
        'Content-Type': 'application/json'
    },
    method='POST'
)

with urllib.request.urlopen(req) as resp:
    result = json.loads(resp.read().decode())
    print('Full response keys:', list(result.keys()))
    print('Properties:', json.dumps(result.get('properties'), indent=2))
    db_id = result.get('id')
    
    # Try adding a row
    page_payload = {
        'parent': {'database_id': db_id},
        'properties': {
            'Event Name': {'title': [{'text': {'content': 'Test Event'}}]},
            'Date': {'date': {'start': '2026-12-19'}}
        }
    }
    page_req = urllib.request.Request(
        'https://api.notion.com/v1/pages',
        data=json.dumps(page_payload).encode(),
        headers={
            'Authorization': 'Bearer ' + token,
            'Notion-Version': '2026-03-11',
            'Content-Type': 'application/json'
        },
        method='POST'
    )
    try:
        with urllib.request.urlopen(page_req) as page_resp:
            page_result = json.loads(page_resp.read().decode())
            print('Created page:', page_result.get('id'))
    except Exception as e:
        print('Page creation error:', e)
        if hasattr(e, 'read'):
            print(e.read().decode())
