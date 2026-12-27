from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER

# Create PDF document
pdf_path = 'github_annesha_report.pdf'
doc = SimpleDocTemplate(pdf_path, pagesize=letter, topMargin=0.75*inch, bottomMargin=0.75*inch)
story = []

styles = getSampleStyleSheet()

# Custom styles
title_style = ParagraphStyle(
    'CustomTitle',
    parent=styles['Title'],
    fontSize=20,
    spaceAfter=6,
    textColor=colors.HexColor('#1a1a2e'),
    alignment=TA_CENTER
)

section_style = ParagraphStyle(
    'SectionHeader',
    parent=styles['Heading1'],
    fontSize=14,
    spaceBefore=16,
    spaceAfter=8,
    textColor=colors.HexColor('#16213e'),
)

subsection_style = ParagraphStyle(
    'SubSectionHeader',
    parent=styles['Heading2'],
    fontSize=12,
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

# ===== TITLE PAGE =====
story.append(Spacer(1, 1.5*inch))
story.append(Paragraph('GitHub Search Report', title_style))
story.append(Paragraph('<b>Annesha Mishra Journal Website</b>', title_style))
story.append(Spacer(1, 0.3*inch))
story.append(Paragraph(f'Generated: December 6, 2026', body_style))
story.append(Paragraph(f'Search Performed By: Covlnt AI Assistant', body_style))
story.append(PageBreak())

# ===== SEARCH SUMMARY =====
story.append(Paragraph('1. Search Summary', section_style))
story.append(Spacer(1, 0.1*inch))

search_summary = [
    ['Search Query', 'Type', 'Results Found'],
    ['annesha mishra journal', 'Repositories', '0'],
    ['annesha mishra', 'Repositories', '0'],
    ['annesha mishra', 'Users', '0'],
    ['annesha mishra', 'Pull Requests', '1'],
]
summary_table = Table(search_summary, colWidths=[2.5*inch, 1.5*inch, 2*inch])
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
story.append(summary_table)
story.append(Spacer(1, 0.2*inch))

# ===== DETAILED RESULTS =====
story.append(Paragraph('2. Detailed Search Results', section_style))
story.append(Spacer(1, 0.1*inch))

story.append(Paragraph('<b>Repository Search: "annesha mishra journal"</b>', subsection_style))
story.append(Paragraph('No repositories found matching this query on public GitHub.', body_style))
story.append(Spacer(1, 0.1*inch))

story.append(Paragraph('<b>Repository Search: "annesha mishra"</b>', subsection_style))
story.append(Paragraph('No repositories found matching this query on public GitHub.', body_style))
story.append(Spacer(1, 0.1*inch))

story.append(Paragraph('<b>User Search: "annesha mishra"</b>', subsection_style))
story.append(Paragraph('No GitHub users found matching this name.', body_style))
story.append(Spacer(1, 0.1*inch))

story.append(Paragraph('<b>Pull Request Search: "annesha mishra"</b>', subsection_style))
story.append(Paragraph('1 pull request match found, but no specific details accessible via public search.', body_style))
story.append(Spacer(1, 0.2*inch))

# ===== YOUR GITHUB PROFILE =====
story.append(Paragraph('3. Your GitHub Profile (frhn9204-creator)', section_style))
story.append(Spacer(1, 0.1*inch))

profile_data = [
    ['Field', 'Value'],
    ['Username', 'frhn9204-creator'],
    ['GitHub ID', '240337199'],
    ['Account Created', 'October 26, 2025'],
    ['Last Updated', 'November 30, 2026'],
    ['Account Type', 'User'],
    ['Public Repositories', '3'],
    ['Public Gists', '0'],
    ['Followers', '0'],
    ['Following', '0'],
    ['Organizations', '0'],
]
profile_table = Table(profile_data, colWidths=[2*inch, 4*inch])
profile_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16213e')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 10),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ('TOPPADDING', (0, 0), (-1, -1), 6),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
]))
story.append(profile_table)
story.append(Spacer(1, 0.2*inch))

# ===== YOUR REPOSITORIES =====
story.append(Paragraph('4. Your Public Repositories', section_style))
story.append(Spacer(1, 0.1*inch))

repos_data = [
    ['Repository', 'Language', 'Stars', 'Forks', 'Private'],
    ['public-pulse-board', 'TypeScript', '0', '0', 'No'],
    ['thepainter', 'TypeScript', '0', '0', 'No'],
    ['voice-up', 'TypeScript', '0', '0', 'No'],
]
repos_table = Table(repos_data, colWidths=[2*inch, 1.2*inch, 0.8*inch, 0.8*inch, 1.2*inch])
repos_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f3460')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ('ALIGN', (0, 1), (0, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 10),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ('TOPPADDING', (0, 0), (-1, -1), 8),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
]))
story.append(repos_table)
story.append(Spacer(1, 0.2*inch))

# ===== RECENT ACTIVITY =====
story.append(Paragraph('5. Recent Activity (Last 30 Days)', section_style))
story.append(Spacer(1, 0.1*inch))

activity_data = [
    ['Event Type', 'Repository', 'Date (UTC)'],
    ['PushEvent', 'frhn9204-creator/voice-up', '2026-11-30 07:30:38'],
    ['PushEvent', 'frhn9204-creator/voice-up', '2026-11-30 07:25:50'],
    ['PushEvent', 'frhn9204-creator/voice-up', '2026-11-30 07:26:41'],
]
activity_table = Table(activity_data, colWidths=[1.5*inch, 2.5*inch, 2*inch])
activity_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 10),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ('TOPPADDING', (0, 0), (-1, -1), 8),
    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d0d0')),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
]))
story.append(activity_table)
story.append(Spacer(1, 0.3*inch))

# ===== CONCLUSIONS =====
story.append(Paragraph('6. Conclusions & Recommendations', section_style))
story.append(Spacer(1, 0.1*inch))

conclusions = [
    "No 'Annesha Mishra journal website' repository exists on public GitHub - search returned zero results for repositories, users, or organizations.",
    "The project may be in a private repository (not searchable via public GitHub).",
    "The project may use a different name on GitHub (different spelling, codename, or abbreviation).",
    "The project may be hosted on a different platform (GitLab, Bitbucket, self-hosted Git, etc.).",
    "The project may not be on GitHub at all.",
    "Your GitHub account (frhn9204-creator) has 3 public TypeScript repositories but none appear related to this project.",
]

for i, conclusion in enumerate(conclusions, 1):
    story.append(Paragraph(f'{i}. {conclusion}', body_style))
    story.append(Spacer(1, 0.05*inch))

story.append(Spacer(1, 0.2*inch))

# ===== RECOMMENDATIONS =====
story.append(Paragraph('Recommendations:', subsection_style))
story.append(Spacer(1, 0.1*inch))

recommendations = [
    "Check private repositories if you have access - they won't appear in public search.",
    "Try alternative spellings: 'Anisha', 'Annesha', 'Mishra' alone, or project codenames.",
    "Check other platforms: GitLab, Bitbucket, SourceForge, or self-hosted Git instances.",
    "Search by technology/framework if known (e.g., Next.js, React, Django) combined with keywords.",
    "Ask for the exact repository name or URL if someone shared this project with you.",
]

for i, rec in enumerate(recommendations, 1):
    story.append(Paragraph(f'{i}. {rec}', body_style))
    story.append(Spacer(1, 0.05*inch))

story.append(Spacer(1, 0.3*inch))

# ===== FOOTER =====
story.append(Paragraph('---', body_style))
story.append(Paragraph(
    f'<i>Report generated on December 6, 2026 using GitHub REST API v3 and public web search. '
    f'Data reflects public information available at time of generation. '
    f'Private repositories, private gists, and private activity are not included.</i>',
    ParagraphStyle('Footer', parent=body_style, fontSize=8, textColor=colors.HexColor('#888888'), alignment=TA_CENTER)
))

# Build PDF
doc.build(story)
print(f'PDF report generated successfully at {pdf_path}')