import json, urllib.request

token = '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'
page_id = '437f4e2a-43c5-801d-ae7e-e011937ba66e'

payload = {
  'parent': {'type': 'page_id', 'page_id': page_id},
  'title': [{'type': 'text', 'text': {'content': 'Events Database'}}],
  'properties': {
    'Event Name': {'title': {}},
    'Date': {'date': {}},
    'Status': {'select': {'options': [
      {'name': 'Planned', 'color': 'blue'},
      {'name': 'In Progress', 'color': 'yellow'},
      {'name': 'Done', 'color': 'green'}
    ]}},
    'Owner': {'select': {'options': [
      {'name': 'Farhan', 'color': 'purple'},
      {'name': 'Anisha ji', 'color': 'pink'},
      {'name': 'Intern', 'color': 'gray'}
    ]}},
    'Event Type': {'select': {'options': [
      {'name': 'Workshop', 'color': 'blue'},
      {'name': 'Open Mic', 'color': 'orange'},
      {'name': 'Secret Center', 'color': 'red'},
      {'name': 'MUN', 'color': 'green'}
    ]}},
    'Notes': {'rich_text': {}}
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
    print('Database ID:', result.get('id'))
    print('Database URL:', result.get('url'))
    print('Properties:', list(result.get('properties', {}).keys()))
