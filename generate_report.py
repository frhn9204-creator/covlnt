from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
import json
import urllib.request
import io

# Fetch data
user_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator').read())
repos_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator/repos').read())

# Create PDF document
pdf_path = 'github_report.pdf'
doc = SimpleDocTemplate(pdf_path, pagesize=letter)
story = []

# Add title
styles = getSampleStyleSheet()
title_style = styles['Title']
title = Paragraph('GitHub Profile Report for frhn9204-creator', title_style)
story.append(title)
story.append(Spacer(1, 0.25 * inch))

# Add user info
user_info = '<b>User Information:</b><br/>'
user_info += f'Name: {user_data.get("name", "N/A")}<br/>'
user_info += f'Login: {user_data.get("login")}<br/>'
user_info += f'Public Repositories: {user_data.get("public_repos")}<br/>'
user_info += f'Created At: {user_data.get("created_at")}<br/>'
user_info += f'Updated At: {user_data.get("updated_at")}<br/>'
user_info += f'Avatar URL: <a href="{user_data.get("avatar_url")}">{user_data.get("avatar_url")}</a><br/>'
user_info += f'GitHub Profile: <a href="{user_data.get("html_url")}">{user_data.get("html_url")}</a>'
story.append(Paragraph(user_info, styles['Normal']))
story.append(Spacer(1, 0.2 * inch))

# Add repositories info
repo_info = '<b>Repositories:</b><br/>'
for repo in repos_data:
    repo_info += f'<b>{repo.get("name")}</b><br/>'
    repo_info += f'Description: {repo.get("description", "N/A")}<br/>'
    repo_info += f'Language: {repo.get("language", "N/A")}<br/>'
    repo_info += f'Stars: {repo.get("stargazers_count")}<br/>'
    repo_info += f'Forks: {repo.get("forks_count")}<br/>'
    repo_info += f'Created At: {repo.get("created_at")}<br/>'
    repo_info += f'Updated At: {repo.get("updated_at")}<br/>'
    repo_info += f'Default Branch: {repo.get("default_branch")}<br/>'
    repo_info += f'GitHub URL: <a href="{repo.get("html_url")}">{repo.get("html_url")}</a><br/><br/>'
story.append(Paragraph(repo_info, styles['Normal']))

# Build PDF
doc.build(story)
print(f'PDF report generated successfully at {pdf_path}')