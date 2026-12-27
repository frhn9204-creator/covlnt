import json
import urllib.request

# Fetch user data
user_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator').read())
print('=== USER INFO ===')
for key, val in user_data.items():
    print(f'{key}: {val}')

print()
# Fetch repos
repos_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator/repos?per_page=100').read())
print(f'=== REPOSITORIES ({len(repos_data)} total) ===')
for repo in repos_data:
    print(f'{repo["name"]} - {repo.get("description", "N/A")} - {repo.get("language", "N/A")} - Stars: {repo["stargazers_count"]} - Forks: {repo["forks_count"]} - Private: {repo["private"]}')

print()
# Fetch orgs
orgs_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator/orgs').read())
print(f'=== ORGANIZATIONS ({len(orgs_data)} total) ===')
for org in orgs_data:
    print(f'{org["login"]} - {org.get("description", "N/A")}')

# Fetch events (public activity)
events_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator/events/public?per_page=30').read())
print(f'\n=== RECENT PUBLIC EVENTS ({len(events_data)} events) ===')
for event in events_data:
    print(f'{event["type"]} - {event["repo"]["name"]} - {event["created_at"]}')