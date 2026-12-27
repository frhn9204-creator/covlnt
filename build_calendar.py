import json, urllib.request

token = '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'
page_id = '437f4e2a-43c5-801d-ae7e-e011937ba66e'

def para(text):
    return {
        'object': 'block',
        'type': 'paragraph',
        'paragraph': {
            'rich_text': [{'type': 'text', 'text': {'content': text}}]
        }
    }

def heading(level, text):
    key = 'heading_' + str(level)
    return {
        'object': 'block',
        'type': key,
        key: {
            'rich_text': [{'type': 'text', 'text': {'content': text}}]
        }
    }

blocks = [
    heading(1, 'Event Calendar'),
    para('Events for Farhan & Anisha'),
    heading(2, 'Upcoming Events'),
    para('1. Workshop - Saturday, 19 Dec 2026 (Owner: Farhan | Type: Workshop | Status: Planned)'),
    para('2. Open Mic - Sunday, 20 Dec 2026 (Owner: Farhan | Type: Open Mic | Status: Planned)'),
    para('3. Secret Center - 25 Dec 2026 (Owner: Anisha ji | Type: Secret Center | Status: Planned)'),
    para('4. Poet MUN - 10 Jan 2027 (Owner: Farhan | Type: MUN | Status: Planned)'),
    heading(2, 'Interns Management'),
    para('Many interns to manage. Intern tracker to be built here.'),
    heading(2, 'Anisha Ji - Notes'),
    para("Anisha ji's complete handle is being managed by me. She is handling the Secret Center event on 25 Dec.")
]

data = {'children': blocks}

req = urllib.request.Request(
    'https://api.notion.com/v1/blocks/' + page_id + '/children',
    data=json.dumps(data).encode(),
    headers={
        'Authorization': 'Bearer ' + token,
        'Notion-Version': '2026-03-11',
        'Content-Type': 'application/json'
    },
    method='PATCH'
)

with urllib.request.urlopen(req) as resp:
    result = json.loads(resp.read().decode())
    print('Added', len(result.get('results', [])), 'blocks successfully')
