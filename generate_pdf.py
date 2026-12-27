from fpdf import FPDF

class PDF(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 15)
        self.cell(0, 10, 'Draft Blog Post: Global Turbulence, AI Infiltration, and Systemic Risks', 0, new_x='LMARGIN', new_y='NEXT', align='C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, new_x='RIGHT', new_y='TOP', align='C')

pdf = PDF()
pdf.add_page()
pdf.set_font('Helvetica', size=12)

# Read the refined markdown
with open('D:/open claw/workspace/blog_script_refined.md', 'r', encoding='utf-8') as file:
    content = file.read()

# Replace any remaining non-latin1 characters
content = content.replace('\u2018', "'").replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u2014', '-').replace('\u2013', '-').replace('\u2026', '...')

pdf.multi_cell(0, 10, content)
pdf.output('D:/open claw/workspace/blog_draft.pdf')
print('PDF created successfully')