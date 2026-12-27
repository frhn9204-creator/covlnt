from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
import json
import urllib.request
from datetime import datetime

# Fetch all data
user_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator').read())
repos_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator/repos?per_page=100').read())
orgs_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator/orgs').read())
events_data = json.loads(urllib.request.urlopen('https://api.github.com/users/frhn9204-creator/events/public?per_page=50').read())

# Get detailed repo info for each repo
detailed_repos = []
for repo in repos_data:
    try:
        # Get languages
        langs_data = json.loads(urllib.request.urlopen(f'https://api.github.com/repos/frhn9204-creator/{repo["name"]}/languages').read())
        # Get commits count (approximate from contributors)
        commits_data = json.loads(urllib.request.urlopen(f'https://api.github.com/repos/frhn9204-creator/{repo["name"]}/commits?per_page=1').read())
        # Get branches
        branches_data = json.loads(urllib.request.urlopen(f'https://api.github.com/repos/frhn9204-creator/{repo["name"]}/branches').read())
        
        repo['languages'] = langs_data
        repo['branches'] = [b['name'] for b in branches_data]
        repo['commits_sample'] = commits_data[0] if commits_data else None
    except:
        repo['languages'] = {}
        repo['branches'] = []
        repo['commits_sample'] = None
    detailed_repos.append(repo)

# Create PDF document
pdf_path = 'github_detailed_report.pdf'
doc = SimpleDocTemplate(pdf_path, pagesize=letter, topMargin=0.75*inch, bottomMargin=0.75*inch)
story = []

styles = getSampleStyleSheet()

# Custom styles
title_style = ParagraphStyle(
    'CustomTitle',
    parent=styles['Title'],
    fontSize=24,
    spaceAfter=6,
    textColor=colors.HexColor('#1a1a2e')
)

subtitle_style = ParagraphStyle(
    'CustomSubtitle',
    parent=styles['Normal'],
    fontSize=12,
    textColor=colors.HexColor('#666666'),
    spaceAfter=20
)

section_style = ParagraphStyle(
    'SectionHeader',
    parent=styles['Heading1'],
    fontSize=16,
    spaceBefore=16,
    spaceAfter=8,
    textColor=colors.HexColor('#16213e'),
    borderWidth=0,
    borderPadding=0,
    borderColor=colors.HexColor('#0f3460'),
)

subsection_style = ParagraphStyle(
    'SubSectionHeader',
    parent=styles['Heading2'],
    fontSize=13,
    spaceBefore=12,
    spaceAfter=6,
    textColor=colors.HexColor('#0f3460'),
)

body_style = ParagraphStyle(
    'CustomBody',
    parent=styles['Normal'],
    fontSize=10,
    leading=14,
    spaceAfter=4,
)

label_style = ParagraphStyle(
    'LabelStyle',
    parent=styles['Normal'],
    fontSize=10,
    leading=14,
    textColor=colors.HexColor('#333333'),
)

# ===== COVER PAGE =====
story.append(Spacer(1, 1.5*inch))
story.append(Paragraph('GitHub Profile Intelligence Report', title_style))
story.append(Spacer(1, 0.15*inch))
story.append(Paragraph(f'<b>User:</b> {user_data.get("login", "frhn9204-creator")}', subtitle_style))
story.append(Paragraph(f'<b>Generated:</b> {datetime.now().strftime("%B %d, %Y at %I:%M %p")}', subtitle_style))
story.append(Paragraph(f'<b>Report ID:</b> GHR-{datetime.now().strftime("%Y%m%d-%H%M%S")}', subtitle_style))
story.append(Spacer(1, 0.5*inch))

# Summary stats table
summary_data = [
    ['Metric', 'Value'],
    ['Account Created', user_data.get('created_at', 'N/A')[:10]],
    ['Last Updated', user_data.get('updated_at', 'N/A')[:10]],
    ['Public Repositories', str(user_data.get('public_repos', 0))],
    ['Public Gists', str(user_data.get('public_gists', 0))],
    ['Followers', str(user_data.get('followers', 0))],
    ['Following', str(user_data.get('following', 0))],
    ['Organizations', str(len(orgs_data))],
    ['Recent Events (30 days)', str(len(events_data))],
]

summary_table = Table(summary_data, colWidths=[2.5*inch, 3.5*inch])
summary_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 10),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ('TOPPADDING', (0, 0), (-1, -1), 8),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e0e0e0')),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
]))

story.append(Paragraph('<b>Account Summary</b>', section_style))
story.append(summary_table)
story.append(PageBreak())

# ===== USER PROFILE SECTION =====
story.append(Paragraph('1. User Profile', section_style))
story.append(Spacer(1, 0.1*inch))

profile_data = [
    ['Field', 'Value'],
    ['Username', user_data.get('login', 'N/A')],
    ['GitHub ID', str(user_data.get('id', 'N/A'))],
    ['Node ID', user_data.get('node_id', 'N/A')],
    ['Account Type', user_data.get('type', 'N/A')],
    ['User View Type', user_data.get('user_view_type', 'N/A')],
    ['Site Admin', 'Yes' if user_data.get('site_admin') else 'No'],
    ['Name', user_data.get('name') or 'Not provided'],
    ['Company', user_data.get('company') or 'Not provided'],
    ['Blog', user_data.get('blog') or 'Not provided'],
    ['Location', user_data.get('location') or 'Not provided'],
    ['Email', user_data.get('email') or 'Not provided (private)'],
    ['Hireable', 'Yes' if user_data.get('hireable') else 'No/Not specified'],
    ['Bio', user_data.get('bio') or 'Not provided'],
    ['Twitter', user_data.get('twitter_username') or 'Not linked'],
    ['Profile URL', f'<link href="{user_data.get("html_url")}">{user_data.get("html_url")}</link>'],
    ['Avatar URL', f'<link href="{user_data.get("avatar_url")}">{user_data.get("avatar_url")}</link>'],
    ['Created At', user_data.get('created_at', 'N/A')],
    ['Updated At', user_data.get('updated_at', 'N/A')],
]

profile_table = Table(profile_data, colWidths=[1.8*inch, 4.2*inch])
profile_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16213e')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ('TOPPADDING', (0, 0), (-1, -1), 6),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
]))

story.append(profile_table)
story.append(Spacer(1, 0.2*inch))

# ===== REPOSITORIES SECTION =====
story.append(Paragraph('2. Repositories Overview', section_style))
story.append(Spacer(1, 0.1*inch))
story.append(Paragraph(f'Total Public Repositories: <b>{len(detailed_repos)}</b>', body_style))
story.append(Spacer(1, 0.1*inch))

for i, repo in enumerate(detailed_repos, 1):
    story.append(Paragraph(f'2.{i} {repo["name"]}', subsection_style))
    
    repo_data = [
        ['Property', 'Details'],
        ['Description', repo.get('description') or 'No description provided'],
        ['Primary Language', repo.get('language') or 'Not detected'],
        ['Visibility', 'Private' if repo.get('private') else 'Public'],
        ['Fork', 'Yes' if repo.get('fork') else 'No'],
        ['Archived', 'Yes' if repo.get('archived') else 'No'],
        ['Disabled', 'Yes' if repo.get('disabled') else 'No'],
        ['Default Branch', repo.get('default_branch', 'N/A')],
        ['Stars', str(repo.get('stargazers_count', 0))],
        ['Watchers', str(repo.get('watchers_count', 0))],
        ['Forks', str(repo.get('forks_count', 0))],
        ['Open Issues', str(repo.get('open_issues_count', 0))],
        ['Size', f'{repo.get("size", 0)} KB'],
        ['Created', repo.get('created_at', 'N/A')[:10]],
        ['Updated', repo.get('updated_at', 'N/A')[:10]],
        ['Pushed', repo.get('pushed_at', 'N/A')[:10] if repo.get('pushed_at') else 'Never'],
        ['GitHub URL', f'<link href="{repo.get("html_url")}">{repo.get("html_url")}</link>'],
        ['Clone URL (HTTPS)', repo.get('clone_url', 'N/A')],
        ['Clone URL (SSH)', repo.get('ssh_url', 'N/A')],
        ['Homepage', repo.get('homepage') or 'Not set'],
    ]
    
    # Add languages
    if repo.get('languages'):
        lang_str = ', '.join([f'{k} ({v} bytes)' for k, v in repo['languages'].items()])
        repo_data.append(['Languages', lang_str])
    else:
        repo_data.append(['Languages', 'Not available'])
    
    # Add branches
    if repo.get('branches'):
        repo_data.append(['Branches', ', '.join(repo['branches'])])
    else:
        repo_data.append(['Branches', 'Not available'])
    
    # Add license
    license_info = repo.get('license')
    if license_info:
        repo_data.append(['License', license_info.get('name', 'Unknown')])
    else:
        repo_data.append(['License', 'Not specified'])
    
    # Add topics
    topics = repo.get('topics', [])
    if topics:
        repo_data.append(['Topics', ', '.join(topics)])
    else:
        repo_data.append(['Topics', 'None'])
    
    repo_table = Table(repo_data, colWidths=[1.5*inch, 4.5*inch])
    repo_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f3460')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    story.append(repo_table)
    story.append(Spacer(1, 0.15*inch))

story.append(PageBreak())

# ===== LANGUAGE STATISTICS =====
story.append(Paragraph('3. Language Statistics', section_style))
story.append(Spacer(1, 0.1*inch))

# Aggregate languages across all repos
all_languages = {}
for repo in detailed_repos:
    for lang, bytes_count in repo.get('languages', {}).items():
        all_languages[lang] = all_languages.get(lang, 0) + bytes_count

if all_languages:
    total_bytes = sum(all_languages.values())
    lang_data = [['Language', 'Bytes', 'Percentage']]
    for lang, bytes_count in sorted(all_languages.items(), key=lambda x: x[1], reverse=True):
        pct = (bytes_count / total_bytes) * 100
        lang_data.append([lang, f'{bytes_count:,}', f'{pct:.1f}%'])
    lang_data.append(['TOTAL', f'{total_bytes:,}', '100.0%'])
    
    lang_table = Table(lang_data, colWidths=[2*inch, 2*inch, 2*inch])
    lang_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 1), (2, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f5f5f5')]),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e8e8e8')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
    ]))
    story.append(lang_table)
else:
    story.append(Paragraph('No language data available for repositories.', body_style))

story.append(Spacer(1, 0.2*inch))

# ===== RECENT ACTIVITY =====
story.append(Paragraph('4. Recent Public Activity (Last 30 Days)', section_style))
story.append(Spacer(1, 0.1*inch))

if events_data:
    # Group events by type
    event_types = {}
    for event in events_data:
        etype = event['type']
        if etype not in event_types:
            event_types[etype] = []
        event_types[etype].append(event)
    
    story.append(Paragraph(f'Total Events: <b>{len(events_data)}</b> across <b>{len(event_types)}</b> event types', body_style))
    story.append(Spacer(1, 0.1*inch))
    
    event_summary_data = [['Event Type', 'Count']]
    for etype, events in sorted(event_types.items(), key=lambda x: len(x[1]), reverse=True):
        event_summary_data.append([etype, str(len(events))])
    
    event_summary_table = Table(event_summary_data, colWidths=[3*inch, 1*inch])
    event_summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16213e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 1), (1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
    ]))
    story.append(event_summary_table)
    story.append(Spacer(1, 0.15*inch))
    
    # Detailed events
    story.append(Paragraph('Detailed Event Log:', subsection_style))
    for event in events_data[:20]:  # Show first 20
        event_detail = [
            ['Field', 'Value'],
            ['Type', event['type']],
            ['Repository', event['repo']['name']],
            ['Created At', event['created_at']],
            ['Actor', event['actor']['login']],
        ]
        
        # Add payload details for PushEvent
        if event['type'] == 'PushEvent' and 'payload' in event:
            payload = event['payload']
            if 'commits' in payload:
                event_detail.append(['Commits', str(len(payload['commits']))])
                if payload['commits']:
                    first_commit = payload['commits'][0]
                    event_detail.append(['Latest Commit', first_commit.get('message', 'N/A')[:80]])
                    event_detail.append(['Commit SHA', first_commit.get('sha', 'N/A')[:12]])
        
        event_table = Table(event_detail, colWidths=[1.2*inch, 4.8*inch])
        event_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f3460')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#d0d0d0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(event_table)
        story.append(Spacer(1, 0.05*inch))
else:
    story.append(Paragraph('No recent public activity found.', body_style))

story.append(PageBreak())

# ===== ORGANIZATIONS =====
story.append(Paragraph('5. Organizations', section_style))
story.append(Spacer(1, 0.1*inch))

if orgs_data:
    for org in orgs_data:
        org_data = [
            ['Field', 'Value'],
            ['Login', org.get('login', 'N/A')],
            ['ID', str(org.get('id', 'N/A'))],
            ['Node ID', org.get('node_id', 'N/A')],
            ['URL', f'<link href="{org.get("url")}">{org.get("url")}</link>'],
            ['Description', org.get('description') or 'No description'],
        ]
        org_table = Table(org_data, colWidths=[1.5*inch, 4.5*inch])
        org_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        story.append(org_table)
        story.append(Spacer(1, 0.1*inch))
else:
    story.append(Paragraph('No organizations found for this user.', body_style))

story.append(PageBreak())

# ===== REPOSITORY COMPARISON =====
story.append(Paragraph('6. Repository Comparison Matrix', section_style))
story.append(Spacer(1, 0.1*inch))

if detailed_repos:
    comparison_data = [
        ['Repository', 'Language', 'Stars', 'Forks', 'Issues', 'Size (KB)', 'Created', 'Last Push', 'License']
    ]
    for repo in detailed_repos:
        license_name = 'None'
        if repo.get('license'):
            license_name = repo['license'].get('name', 'Unknown')[:20]
        comparison_data.append([
            repo['name'][:25],
            repo.get('language') or 'N/A',
            str(repo.get('stargazers_count', 0)),
            str(repo.get('forks_count', 0)),
            str(repo.get('open_issues_count', 0)),
            str(repo.get('size', 0)),
            repo.get('created_at', 'N/A')[:10],
            repo.get('pushed_at', 'N/A')[:10] if repo.get('pushed_at') else 'Never',
            license_name,
        ])
    
    comp_table = Table(comparison_data, colWidths=[1.1*inch, 0.7*inch, 0.45*inch, 0.45*inch, 0.45*inch, 0.55*inch, 0.7*inch, 0.7*inch, 0.9*inch])
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
    ]))
    story.append(comp_table)

story.append(Spacer(1, 0.3*inch))

# ===== FOOTER =====
story.append(Paragraph('---', body_style))
story.append(Paragraph(
    f'<i>Report generated on {datetime.now().strftime("%B %d, %Y at %I:%M %p")} '
    f'using GitHub REST API v3. Data reflects public information available at time of generation. '
    f'Private repositories, private gists, and private activity are not included.</i>',
    ParagraphStyle('Footer', parent=body_style, fontSize=8, textColor=colors.HexColor('#888888'), alignment=TA_CENTER)
))

# Build PDF
doc.build(story)
print(f'Detailed PDF report generated successfully at {pdf_path}')