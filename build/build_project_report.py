from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'deliverables' / 'Vanguard_AI_ERP_Project_Report.docx'
ASSETS = ROOT / 'deliverables' / 'assets'

NAVY = '14213D'
INDIGO = '4F46E5'
LIGHT = 'EEF2FF'
PALE = 'F7F8FC'
GRID = 'D9D9D9'
GREY = '5B6472'


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd')
        tc_pr.append(shd)
    shd.set(qn('w:fill'), fill)


def set_cell_border(cell, color=GRID):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in('w:tcBorders')
    if borders is None:
        borders = OxmlElement('w:tcBorders')
        tc_pr.append(borders)
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        tag = qn(f'w:{edge}')
        element = borders.find(tag)
        if element is None:
            element = OxmlElement(f'w:{edge}')
            borders.append(element)
        element.set(qn('w:val'), 'single')
        element.set(qn('w:sz'), '6')
        element.set(qn('w:space'), '0')
        element.set(qn('w:color'), color)


def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in('w:tcMar')
    if tc_mar is None:
        tc_mar = OxmlElement('w:tcMar')
        tc_pr.append(tc_mar)
    for m, v in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tc_mar.find(qn(f'w:{m}'))
        if node is None:
            node = OxmlElement(f'w:{m}')
            tc_mar.append(node)
        node.set(qn('w:w'), str(v))
        node.set(qn('w:type'), 'dxa')


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement('w:tblHeader')
    tbl_header.set(qn('w:val'), 'true')
    tr_pr.append(tbl_header)


def set_col_width(cell, inches):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn('w:tcW'))
    if tc_w is None:
        tc_w = OxmlElement('w:tcW')
        tc_pr.append(tc_w)
    tc_w.set(qn('w:w'), str(int(inches * 1440)))
    tc_w.set(qn('w:type'), 'dxa')


def add_field(run, field):
    fld_char1 = OxmlElement('w:fldChar')
    fld_char1.set(qn('w:fldCharType'), 'begin')
    instr_text = OxmlElement('w:instrText')
    instr_text.set(qn('xml:space'), 'preserve')
    instr_text.text = field
    fld_char2 = OxmlElement('w:fldChar')
    fld_char2.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)


def set_font(run, name='Times New Roman', size=12, bold=False, italic=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:ascii'), name)
    run._element.rPr.rFonts.set(qn('w:hAnsi'), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_text(paragraph, text, **kwargs):
    run = paragraph.add_run(text)
    set_font(run, **kwargs)
    return run


def normal_paragraph(doc, text='', align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=7, first_line=0.28):
    p = doc.add_paragraph()
    p.alignment = align
    fmt = p.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = 1.18
    if first_line:
        fmt.first_line_indent = Inches(first_line)
    add_text(p, text, size=11)
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Inches(0.25 + level * 0.25)
    p.paragraph_format.first_line_indent = Inches(-0.14)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.08
    add_text(p, text, size=10.5)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f'Heading {level}')
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(14 if level == 1 else 9)
    p.paragraph_format.space_after = Pt(6 if level == 1 else 4)
    r = p.add_run(text)
    set_font(r, size={1: 15, 2: 13, 3: 11.5}.get(level, 11), bold=True, color='000000')
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(8)
    add_text(p, text, size=9.5, italic=True)
    return p


def add_table(doc, headers, rows, widths=None, caption=None, font_size=9.2):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(7)
        p.paragraph_format.space_after = Pt(3)
        add_text(p, caption, size=9.8, bold=True)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = ''
        set_cell_shading(cell, NAVY)
        set_cell_border(cell)
        set_cell_margins(cell)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if widths:
            set_col_width(cell, widths[i])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        add_text(p, str(h), size=font_size, bold=True, color='FFFFFF')
    for ridx, row in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cell = cells[i]
            cell.text = ''
            set_cell_border(cell)
            set_cell_margins(cell)
            if ridx % 2 == 1:
                set_cell_shading(cell, PALE)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if widths:
                set_col_width(cell, widths[i])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.03
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 and len(str(value)) < 16 else WD_ALIGN_PARAGRAPH.LEFT
            add_text(p, str(value), size=font_size)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_code(doc, lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.right_indent = Inches(0.25)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p_pr = p._p.get_or_add_pPr()
        shade = OxmlElement('w:shd')
        shade.set(qn('w:fill'), 'F2F4F7')
        p_pr.append(shade)
        add_text(p, line, name='Consolas', size=8.3)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def front_title(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(16)
    try:
        p.add_run().add_picture(str(ASSETS / 'garment_factory_cover.png'), width=Inches(6.5))
    except Exception:
        pass
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(12)
    add_text(p, 'VANGUARD AI ERP', size=25, bold=True, color='000000')
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(24)
    add_text(p, 'An Intelligent ERP Platform for Garment Manufacturing, Sales Operations, and Secure AI Assisted Data Exploration', size=14, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(22)
    add_text(p, 'PROJECT REPORT', size=14, bold=True)
    lines = [
        'Submitted in partial fulfillment of the requirements for the award of the degree of',
        '[Degree Name and Branch]',
        '',
        'Submitted by',
        '[Student Name]  |  [Enrollment Number]',
        '',
        'Under the guidance of',
        '[Guide Name and Designation]',
        '',
        '[Department Name]',
        '[College or University Name]',
        '[Academic Session 20XX-XX]'
    ]
    for text in lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(3)
        add_text(p, text, size=11.5, bold=text in {'Submitted by', 'Under the guidance of'})


def declaration(doc):
    add_heading(doc, 'DECLARATION', 1)
    normal_paragraph(doc, 'I, [Student Name], bearing enrollment number [Enrollment Number], hereby declare that the project report entitled “Vanguard AI ERP: An Intelligent ERP Platform for Garment Manufacturing, Sales Operations, and Secure AI Assisted Data Exploration” is my original work. I prepared this report under the guidance of [Guide Name and Designation] and submitted it in partial fulfillment of the academic requirements of [College or University Name].')
    normal_paragraph(doc, 'I further declare that this work has not been submitted, in whole or in part, to any other university or institution for the award of a degree, diploma, certificate, or any other academic qualification. Where ideas, frameworks, libraries, or documentation from other sources have informed this work, I have acknowledged them in the references.')
    normal_paragraph(doc, 'The implementation described in this report corresponds to the Vanguard AI ERP project repository reviewed during preparation of this document. The report distinguishes between implemented functionality, offline demonstration behavior, and future recommendations.')
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(54)
    add_text(p, 'Place: ____________________', size=11)
    p = doc.add_paragraph()
    add_text(p, 'Date: _____________________', size=11)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(12)
    add_text(p, 'Signature of Student', size=11, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_text(p, '[Student Name]', size=11)


def student_certificate(doc):
    add_heading(doc, 'STUDENT CERTIFICATE', 1)
    normal_paragraph(doc, 'This is to certify that [Student Name], bearing enrollment number [Enrollment Number], has completed the work presented in the project report entitled “Vanguard AI ERP: An Intelligent ERP Platform for Garment Manufacturing, Sales Operations, and Secure AI Assisted Data Exploration.” The work forms part of the Mini Project, Internship, or Design Project requirements, as applicable to the student’s academic scheme.')
    normal_paragraph(doc, 'The student has carried out the work during the period [Start Month Year] to [End Month Year]. The report records the analysis, design, implementation approach, and verification material associated with the submitted system.')
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(64)
    add_text(p, 'Student Signature: ____________________________', size=11)
    p = doc.add_paragraph()
    add_text(p, 'Student Name: [Student Name]', size=11)
    p = doc.add_paragraph()
    add_text(p, 'Enrollment Number: [Enrollment Number]', size=11)
    p = doc.add_paragraph()
    add_text(p, 'Date: ____________________________', size=11)


def guide_certificate(doc):
    add_heading(doc, 'GUIDE CERTIFICATE', 1)
    normal_paragraph(doc, 'This is to certify that the Design Project titled “Vanguard AI ERP: An Intelligent ERP Platform for Garment Manufacturing, Sales Operations, and Secure AI Assisted Data Exploration” has been carried out by [Student Name], bearing enrollment number [Enrollment Number], under my supervision and guidance.')
    normal_paragraph(doc, 'To the best of my knowledge, the work presented in this report is suitable for submission as a Design Project report. The student has demonstrated an understanding of enterprise data organization, web application implementation, AI assisted querying, semantic search, and secure query handling in the context of a garment manufacturing ERP application.')
    normal_paragraph(doc, 'This certificate is intended for the Design Project submission. If the report is submitted as an internship report, this page may be replaced by the organization’s internship completion certificate in accordance with institutional requirements.')
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(72)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_text(p, 'Signature of Guide: ____________________________', size=11)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_text(p, 'Name: [Guide Name]', size=11)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_text(p, 'Designation and Department: [Designation]', size=11)


def acknowledgments(doc):
    add_heading(doc, 'ACKNOWLEDGMENTS', 1)
    normal_paragraph(doc, 'I express my sincere gratitude to [Guide Name] for the guidance, review, and encouragement provided throughout this project. The guidance helped me connect the problem of apparel operations management with the practical design of a web based ERP system.')
    normal_paragraph(doc, 'I am thankful to the faculty members of [Department Name] and [College or University Name] for providing the academic foundation and facilities required to undertake the work. I also acknowledge my classmates, friends, and family for their constructive feedback and support during planning, implementation, and documentation.')
    normal_paragraph(doc, 'The project makes use of open-source frameworks and model ecosystems including React, FastAPI, PostgreSQL compatible services, Vanna, ChromaDB, PyTorch, and the CLIP model family. Their documentation and developer communities made it possible to explore an end-to-end application that combines familiar ERP workflows with AI assisted data interaction.')
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(36)
    add_text(p, '[Student Name]', size=11, bold=True)


def abstract(doc):
    add_heading(doc, 'ABSTRACT', 1)
    normal_paragraph(doc, 'Garment manufacturers manage product styles, fabric attributes, suppliers, buyers, sales orders, technical packs, and invoices across several connected business processes. Conventional systems often make this information available only through fixed forms or SQL interfaces, which can delay exploratory work for nontechnical users. Vanguard AI ERP addresses this problem with an apparel focused enterprise resource planning application that combines a React based user interface, a FastAPI service layer, a PostgreSQL compatible data model, natural language to SQL interaction, and multimodal product search.')
    normal_paragraph(doc, 'The platform organizes six core business entities: suppliers, buyers, finished goods, tech packs, sales orders, and sales invoices. It provides a dashboard for operational visibility, product and finished-goods exploration, a natural language query workspace, and an image search workspace. The natural language feature trains Vanna with the project schema, operational documentation, and sample SQL pairs. A streaming endpoint returns progress events, generated SQL, and query results. Before dynamic SQL reaches the database, the backend applies a read-only validation gate that permits SELECT or WITH statements, removes comments, rejects stacked statements and forbidden keywords, blocks system catalog references, injects a limit where required, and applies a statement timeout.')
    normal_paragraph(doc, 'For visual discovery, the system uses the CLIP model to generate normalized text or image embeddings and searches a persistent ChromaDB collection populated from a local cache. The returned style numbers drive a product lookup in the finished-goods catalog, allowing users to browse visually related garments or search with a natural language description. The frontend also supports an offline demonstration mode that uses mock data if the configured API or database services are unavailable.')
    normal_paragraph(doc, 'This report documents the problem context, requirements, data design, architecture, implementation choices, verification strategy, limitations, and future work. The project demonstrates a practical pattern for introducing AI assisted interaction into a bounded ERP domain while retaining explicit operational controls around data access.')
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.first_line_indent = Inches(0)
    add_text(p, 'Keywords: ', size=11, bold=True)
    add_text(p, 'ERP, garment manufacturing, React, FastAPI, PostgreSQL, natural language to SQL, Vanna, CLIP, ChromaDB, semantic search, application security.', size=11)


def toc(doc):
    add_heading(doc, 'TABLE OF CONTENTS', 1)
    entries = [
        ('Declaration', ''), ('Student Certificate', ''), ('Guide Certificate', ''), ('Acknowledgments', ''), ('Abstract', ''),
        ('List of Figures', ''), ('List of Tables', ''), ('Abbreviations', ''),
        ('Chapter 1  Introduction', ''), ('1.1 Background and motivation', ''), ('1.2 Problem statement', ''), ('1.3 Objectives and scope', ''),
        ('Chapter 2  Technology and domain study', ''), ('2.1 ERP in garment operations', ''), ('2.2 AI assisted information access', ''), ('2.3 Technology stack rationale', ''),
        ('Chapter 3  Requirements analysis', ''), ('3.1 Stakeholders and use cases', ''), ('3.2 Functional and nonfunctional requirements', ''),
        ('Chapter 4  System design', ''), ('4.1 Architecture and information flow', ''), ('4.2 Data model and API design', ''),
        ('Chapter 5  Implementation', ''), ('5.1 Frontend implementation', ''), ('5.2 Backend and AI services', ''), ('5.3 Deployment configuration', ''),
        ('Chapter 6  Verification and evaluation', ''), ('6.1 Verification approach', ''), ('6.2 Test cases and traceability', ''),
        ('Chapter 7  Results and user workflow', ''), ('7.1 Dashboard and catalog workflow', ''), ('7.2 AI query and visual search workflow', ''),
        ('Chapter 8  Security, limitations, and risk treatment', ''), ('Chapter 9  Conclusion and future work', ''),
        ('References', ''), ('Appendix A  API and data dictionary', ''), ('Appendix B  Setup and demonstration guide', '')
    ]
    for label, page in entries:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.18 if label[:1].isdigit() else 0)
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.space_after = Pt(2)
        add_text(p, label, size=10.2, bold=label.startswith('Chapter') or label in {'References'} or label.startswith('Appendix'))
    normal_paragraph(doc, 'The electronic version uses heading styles throughout the document so that a word processor can generate or refresh page-numbered navigation after any institution-specific changes to the preliminary pages.', align=WD_ALIGN_PARAGRAPH.LEFT, before=8, after=0, first_line=0)


def lists_and_abbrev(doc):
    add_heading(doc, 'LIST OF FIGURES', 1)
    for t in [
        'Figure 4.1  Logical architecture of Vanguard AI ERP',
        'Figure 5.1  Dashboard preview from the implemented frontend',
        'Figure 7.1  Finished goods and search experience'
    ]:
        normal_paragraph(doc, t, align=WD_ALIGN_PARAGRAPH.LEFT, after=4, first_line=0)
    page_break(doc)
    add_heading(doc, 'LIST OF TABLES', 1)
    for t in [
        'Table 1.1  Project objectives and success criteria',
        'Table 2.1  Technology stack and role',
        'Table 3.1  Functional requirements',
        'Table 3.2  Nonfunctional requirements',
        'Table 4.1  Component responsibilities',
        'Table 4.2  Core entity relationships',
        'Table 4.3  API contract summary',
        'Table 5.1  SQL sandbox rules',
        'Table 6.1  Verification matrix',
        'Table 7.1  User workflow evidence',
        'Table 8.1  Current limitations and planned controls',
        'Table A.1  Data dictionary'
    ]:
        normal_paragraph(doc, t, align=WD_ALIGN_PARAGRAPH.LEFT, after=4, first_line=0)
    page_break(doc)
    add_heading(doc, 'ABBREVIATIONS', 1)
    rows = [
        ('AI', 'Artificial Intelligence'), ('API', 'Application Programming Interface'), ('CORS', 'Cross-Origin Resource Sharing'),
        ('CLIP', 'Contrastive Language-Image Pretraining'), ('DDL', 'Data Definition Language'), ('DML', 'Data Manipulation Language'),
        ('ERP', 'Enterprise Resource Planning'), ('LLM', 'Large Language Model'), ('NL-to-SQL', 'Natural Language to Structured Query Language'),
        ('ORM', 'Object Relational Mapping'), ('PoLP', 'Principle of Least Privilege'), ('SSE', 'Server-Sent Events'),
        ('UI', 'User Interface'), ('UX', 'User Experience'), ('Vite', 'Frontend build tool used with React')
    ]
    add_table(doc, ['Term', 'Meaning'], rows, [1.45, 5.05], caption='Table 0.1  Abbreviations used in this report', font_size=9.6)


def chapter_1(doc):
    add_heading(doc, 'CHAPTER 1  INTRODUCTION', 1)
    add_heading(doc, '1.1 Background and motivation', 2)
    normal_paragraph(doc, 'Garment manufacturing is a coordination-intensive business. A single style can carry fabric, GSM, colour, print, season, brand, supplier, cost, selling price, image, technical-pack, buyer, order, shipment, and invoice information. These attributes are meaningful only when users can relate them across the product lifecycle. A sales team may need the latest order position for a buyer, a sourcing manager may compare suppliers and lead times, and a design team may need to find visually similar styles in the catalog. Fragmented spreadsheets and fixed reports slow these tasks because the user must first know where the information resides and how to query it.')
    normal_paragraph(doc, 'Enterprise Resource Planning systems address this fragmentation by placing operational records in a shared information structure. However, conventional ERP interfaces tend to assume that every question has already been anticipated as a report, menu, or filter. Vanguard AI ERP explores a different interaction model for an apparel context. It keeps the underlying domain entities explicit while giving users three complementary ways to access them: structured dashboard views, filter-based catalog exploration, and AI assisted questions or visual search.')
    normal_paragraph(doc, 'The project is deliberately scoped as a practical web application rather than a theoretical model. The frontend contains the pages a user expects to see in a small ERP product, including authentication screens, a dashboard, natural-language query space, product search, image search, and finished-goods explorer. The backend exposes data and AI endpoints through FastAPI. PostgreSQL compatible tables provide the business data structure, while a vector store supports semantic product retrieval.')
    add_heading(doc, '1.2 Problem statement', 2)
    normal_paragraph(doc, 'The target problem is not merely storing garment data. It is enabling people with different levels of technical expertise to locate and interpret connected operational information without giving an AI model uncontrolled access to the database. A user should be able to ask a business question such as “Show unpaid invoices” or “Which suppliers have the highest rating?” and receive a relevant, bounded result. At the same time, the application must avoid allowing a generated SQL statement to alter data, read system catalogs, run multiple statements, or consume an unbounded amount of database time.')
    normal_paragraph(doc, 'A second problem is product discovery. Garment catalogs are visual as well as textual. Searching by style number or category is useful, but a user may remember a colour, silhouette, fabric impression, or reference image instead of an exact identifier. A meaningful solution therefore needs a multimodal path that can compare an image or text description with precomputed garment embeddings and return catalog records in a familiar ERP interface.')
    add_heading(doc, '1.3 Objectives and success criteria', 2)
    rows = [
        ('O1', 'Create a domain-specific ERP data model', 'Six connected tables represent product, commercial, supplier, buyer, technical, and invoice records.'),
        ('O2', 'Provide an operational dashboard', 'The UI can render aggregate counts, trend data, recent orders, and activity data from the backend or a demo fallback.'),
        ('O3', 'Support accessible data exploration', 'Users can filter and search finished goods by style, fabric, supplier, category, season, colour, print, buyer, and GSM range.'),
        ('O4', 'Enable AI assisted queries safely', 'Natural language requests are transformed into SQL, validated, bounded, executed with a read-only preference, and streamed to the UI.'),
        ('O5', 'Add multimodal product retrieval', 'Text or image input produces a CLIP embedding, ChromaDB matches, and ranked product records.'),
        ('O6', 'Keep the system demonstrable', 'The frontend remains usable with mock data when dependent services are not configured.')
    ]
    add_table(doc, ['ID', 'Objective', 'Success criterion'], rows, [0.45, 2.25, 3.8], caption='Table 1.1  Project objectives and success criteria')
    add_heading(doc, '1.4 Scope', 2)
    normal_paragraph(doc, 'The implementation focuses on product information, suppliers, buyers, technical packs, sales orders, and sales invoices. It includes read-oriented analytics and discovery tasks. It does not currently attempt to be a full production ERP covering procurement workflows, materials planning, warehouse scanning, payroll, general ledger, role-based approval chains, or transactional order entry. The word “ERP” in this report therefore refers to a focused, extensible operational platform rather than a replacement for every enterprise module.')
    normal_paragraph(doc, 'The project also separates the live service path from the demonstration path. When the configured backend and database are available, the frontend requests live API data. When they are not, the UI uses local mock records so that navigation, filtering, charts, and scripted demonstrations can still be shown. This choice improves classroom demonstrability but does not replace production deployment controls.')
    add_heading(doc, '1.5 Development approach', 2)
    normal_paragraph(doc, 'The solution follows an incremental full-stack approach. First, the product domain was normalized into relational entities and relationships. Next, a service layer was defined for dashboard statistics, product retrieval, natural-language questions, and image search. Then a React user interface was assembled around these endpoints and a mock-data fallback. Finally, safety logic, deployment configuration, and CI checks were incorporated around the core feature set. This order keeps the domain model visible even where AI components are introduced.')
    normal_paragraph(doc, 'The report uses repository inspection, supplied interface evidence, and source-level traceability to document the system. Live database counts, model accuracy, response time, and semantic-retrieval quality depend on runtime credentials and a populated dataset; they are intentionally not presented here as measured results without a controlled execution environment.')
    add_heading(doc, '1.6 Report organization', 2)
    normal_paragraph(doc, 'Chapter 2 discusses the garment ERP setting and the technology choices. Chapter 3 states requirements. Chapter 4 explains the architecture, database, and API design. Chapter 5 maps the design to the frontend, backend, AI, security, and deployment implementation. Chapters 6 and 7 cover verification and user workflows. Chapter 8 discusses security boundaries, limitations, and risks. The final chapter concludes the work and identifies practical next steps. The appendices provide a compact API and data dictionary plus a setup and demonstration guide.')


def chapter_2(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 2  TECHNOLOGY AND DOMAIN STUDY', 1)
    add_heading(doc, '2.1 ERP in garment operations', 2)
    normal_paragraph(doc, 'Apparel businesses manage a broad mix of structured and visual information. A finished good is not only a saleable item; it also describes a style, fabric construction, weight, colour, print, season, brand, supplier relationship, cost, selling price, and image reference. A technical pack adds construction and wash instructions. Sales orders link buyer demand to individual styles, while invoices connect commercial settlement to orders. An ERP data model must make these relationships explicit so that users can move from a garment to its technical information, commercial status, and partner records without duplicating facts.')
    normal_paragraph(doc, 'The source schema represents this domain with a primary key for each entity. Finished goods use style_number, technical packs point to style_number, sales orders point to style_number, and sales invoices point to sales_order. Foreign-key actions preserve a practical hierarchy: deleting a finished-good record cascades to its technical packs but clears style references in sales orders; deleting an order cascades to its invoices. These choices are suitable for a prototype data model but an operational system would normally add archival, audit, and approval policies before allowing deletion.')
    add_heading(doc, '2.2 AI assisted access to business data', 2)
    normal_paragraph(doc, 'Natural-language querying reduces the need for users to compose SQL or learn a specialized reporting interface. The benefit is strongest for exploratory questions that cross tables or aggregate data, such as identifying overdue invoices, comparing buyers by order value, or listing styles with a certain attribute. The challenge is that a language model may create an invalid, expensive, or unsafe statement. The project handles this by treating model output as untrusted input rather than as an instruction that can run directly against business data.')
    normal_paragraph(doc, 'The backend initializes a Vanna configuration using a ChromaDB vector store and an OpenAI-compatible chat client pointed at OpenRouter. It provides the model with the relevant DDL, domain documentation, and a focused set of example question-SQL pairs. The examples communicate both table names and business conventions, such as the calculation of order total and the allowed order and invoice statuses. This grounding helps the model generate project-specific PostgreSQL syntax rather than relying only on broad language-model knowledge.')
    normal_paragraph(doc, 'Semantic image search solves a related but distinct access problem. CLIP encodes text and images in a shared vector space. In Vanguard AI ERP, the model converts either an uploaded garment image or a text description into an embedding. The application compares that embedding with product embeddings stored in a ChromaDB collection. The result is not a proof that two garments are identical; it is a ranked similarity signal that enables catalog discovery. The final product information still comes from the relational finished_goods table, preserving the ERP record as the source of displayable business facts.')
    add_heading(doc, '2.3 Technology stack rationale', 2)
    rows = [
        ('React 19', 'Frontend view layer', 'Component model supports a multi-page application with interactive charts, search, filters, and stateful user experience.'),
        ('Vite 5', 'Frontend tooling', 'Provides local development and optimized production builds for the React application.'),
        ('Tailwind CSS 3', 'Styling utilities', 'Supports a consistent responsive interface with reusable utility patterns and custom visual treatment.'),
        ('FastAPI', 'Backend API', 'Provides typed Python routes, automatic API documentation, asynchronous endpoints, and straightforward JSON services.'),
        ('pg8000', 'PostgreSQL client', 'Connects the Python backend to a PostgreSQL compatible Supabase service without a compiled driver requirement.'),
        ('Vanna and OpenRouter', 'NL-to-SQL layer', 'Supplies schema-grounded question-to-SQL behavior using an OpenAI-compatible client and vector context.'),
        ('CLIP and PyTorch', 'Multimodal embeddings', 'Creates shared image and text representations for garment similarity search.'),
        ('ChromaDB', 'Vector persistence', 'Stores training and garment embedding vectors for nearest-neighbor retrieval.'),
        ('Docker and GitHub Actions', 'Delivery support', 'Make the frontend/backend split reproducible and add source/build checks on changes.')
    ]
    add_table(doc, ['Technology', 'Role', 'Rationale'], rows, [1.25, 1.45, 3.8], caption='Table 2.1  Technology stack and role', font_size=8.8)
    add_heading(doc, '2.4 Architectural principles used in the project', 2)
    normal_paragraph(doc, 'The application follows a layered responsibility model. Browser components focus on display, navigation, local state, and service calls. The FastAPI backend owns data access, model initialization, SQL validation, embedding queries, and data shaping. PostgreSQL or Supabase remains the transactional data store. ChromaDB holds vector representations used for retrieval. This separation makes it possible to change a UI component or model provider without redesigning the relational schema.')
    normal_paragraph(doc, 'A second principle is graceful degradation. The dashboard, product search, finished-goods page, natural-language page, and image-search page all contain paths that keep the UI usable when external services are unavailable. The fallback is presented as demo data in the interface, not as live information. This separation matters because an attractive demo can otherwise be mistaken for a connected production environment.')
    normal_paragraph(doc, 'A third principle is defense in depth. Generated SQL is checked before it reaches the database, and the configuration supports a separate read-only database account for dynamic queries. The service also limits open-ended results and sets a query timeout. Application-level validation does not remove the need for database permissions, secret handling, rate limiting, and observability, but it creates a clear boundary between an AI suggestion and an executable operation.')
    add_heading(doc, '2.5 Related solution patterns', 2)
    normal_paragraph(doc, 'The project combines patterns that are normally implemented separately: operational dashboarding, faceted catalog search, natural-language analytics, and visual search. The value of combining them is not novelty for its own sake. It is the ability to move from an operational question to a record-level view. For example, a user can inspect a dashboard trend, ask a question about orders, search for an associated product, and review technical attributes within one coherent application. Each pattern remains bounded by the same domain tables and backend service.')
    normal_paragraph(doc, 'The system does not claim that AI replaces conventional ERP reporting or data governance. Structured lists, filters, source records, and stable API contracts remain essential. The AI components act as assisted retrieval layers that can reduce the effort required to formulate questions and locate visual alternatives. This framing keeps the system explainable during a project demonstration and realistic for incremental adoption.')


def chapter_3(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 3  REQUIREMENTS ANALYSIS', 1)
    add_heading(doc, '3.1 Stakeholders and primary use cases', 2)
    normal_paragraph(doc, 'The system serves several overlapping user roles. Administrators need a starting dashboard and access to all pages. Merchandising and sales users need buyer, order, invoice, and style visibility. Design and catalog users need product and visual discovery. Sourcing users need supplier and fabric-oriented filtering. Technical users need to administer model configuration, database credentials, and deployment. The prototype presents a unified administrator interface; role specialization is identified as a future enhancement rather than claimed as a completed feature.')
    rows = [
        ('Administrator', 'Open dashboard; browse status; manage local demo account', 'A single landing point for the application with local profile controls.'),
        ('Merchandiser or sales user', 'Ask about orders, buyers, invoices, and shipment status', 'Question, generated SQL, confidence indicator, and tabular answer when the live service is available.'),
        ('Catalog or design user', 'Search products by text, attributes, or image', 'Filtered product grid or ranked visually similar garments.'),
        ('Sourcing user', 'Compare suppliers, fabrics, GSM, and season', 'Faceted product search backed by live records or mock fallback.'),
        ('Technical operator', 'Configure API, database, embeddings, and containers', 'Environment variables, Docker files, precompute script, and CI pipeline.')
    ]
    add_table(doc, ['Actor', 'Primary interaction', 'Expected outcome'], rows, [1.25, 2.55, 2.7], caption='Table 3.1  Stakeholders and primary use cases', font_size=9.0)
    add_heading(doc, '3.2 Functional requirements', 2)
    rows = [
        ('FR-01', 'Authentication interface', 'The client shall expose login and signup pages and protect application routes when no local user is present.'),
        ('FR-02', 'Dashboard', 'The system shall show summary data, order trends, category-level values, recent orders, and activities.'),
        ('FR-03', 'Products endpoint', 'The backend shall expose finished-goods records for product grids and filters.'),
        ('FR-04', 'Product search', 'The UI shall search and filter product records by relevant garment attributes.'),
        ('FR-05', 'Finished-goods explorer', 'The UI shall support text search, category/season filters, sorting, and pagination.'),
        ('FR-06', 'Natural language query', 'The system shall accept a question, produce safe SQL, execute an allowed query, and return result data.'),
        ('FR-07', 'Image search', 'The system shall accept a text description or base64 image and return up to eight related garment records.'),
        ('FR-08', 'Demo fallback', 'The application shall remain presentable with local mock data when a dependent live service fails.'),
        ('FR-09', 'Configuration', 'The deployment shall permit API and database settings through environment variables.'),
        ('FR-10', 'Continuous checks', 'The repository shall define backend syntax/API checks and a frontend production build workflow.')
    ]
    add_table(doc, ['ID', 'Requirement', 'Description'], rows, [0.65, 1.55, 4.3], caption='Table 3.2  Functional requirements', font_size=8.7)
    add_heading(doc, '3.3 Nonfunctional requirements', 2)
    rows = [
        ('NFR-01', 'Safety', 'Dynamic SQL must be read-only in intent and constrained before execution.'),
        ('NFR-02', 'Responsiveness', 'The UI must support common desktop and responsive layouts without forcing the user through long forms.'),
        ('NFR-03', 'Performance bounds', 'Open-ended dynamic queries must receive a result limit and database statement timeout.'),
        ('NFR-04', 'Reliability', 'The interface should present an explicit offline or demo state when backend calls fail.'),
        ('NFR-05', 'Maintainability', 'Frontend, backend, schema, embedding precompute, containers, and CI definitions should be separately organized.'),
        ('NFR-06', 'Traceability', 'Feature behavior should be understandable from named routes, API endpoints, tables, and scripts.'),
        ('NFR-07', 'Portability', 'Container definitions should describe independent frontend and backend services.'),
        ('NFR-08', 'Usability', 'Business questions and visual search should be usable by users who do not write SQL.')
    ]
    add_table(doc, ['ID', 'Quality attribute', 'Requirement'], rows, [0.65, 1.45, 4.4], caption='Table 3.3  Nonfunctional requirements', font_size=8.8)
    add_heading(doc, '3.4 Data and integration requirements', 2)
    normal_paragraph(doc, 'The relational data requirement is modest but explicit. The backend needs finished goods for catalog browsing and embeddings, suppliers and buyers for partner context, technical packs for construction-related information, sales orders for operational activity, and invoices for payment questions. The dashboard endpoint aggregates several of these entities into a UI-friendly JSON response. The product endpoint returns raw finished-goods rows. The AI endpoints require the business schema and a database connection that is distinct from the vector-store persistence.')
    normal_paragraph(doc, 'The live environment uses values such as SUPABASE_DB_HOST, SUPABASE_DB_NAME, SUPABASE_DB_USER, SUPABASE_DB_PASSWORD, and SUPABASE_DB_PORT. The application optionally supports a SUPABASE_DB_READONLY_USER and password for dynamic query execution. The language-model client receives OPENROUTER_API_KEY. The frontend reads VITE_API_URL. None of these secrets belongs in source control or this report; the deployment configuration expects them through environment files.')
    add_heading(doc, '3.5 Acceptance considerations', 2)
    normal_paragraph(doc, 'For a project demonstration, acceptance should focus on a coherent user path rather than on fabricated production metrics. A reviewer should be able to log in using the documented demo path, navigate between dashboard and product pages, apply a filter, submit a proposed natural-language question, observe an SQL safety response, and use a text or image search path. Where services are configured, the equivalent path should use live data. Where services are not configured, the UI should clearly identify the fallback state.')
    normal_paragraph(doc, 'For production acceptance, the same user path would need additional evidence: authentication against a real identity provider, database role tests, audit trails, model and embedding versioning, load tests, accessibility checks, monitoring, recovery exercises, and data-quality rules. These are deliberate expansion items, not hidden assumptions in the present implementation.')


def chapter_4(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 4  SYSTEM DESIGN', 1)
    add_heading(doc, '4.1 Logical architecture', 2)
    normal_paragraph(doc, 'Vanguard AI ERP uses a browser-to-API architecture. The React application handles routing, protected-route behavior, page state, charts, filters, and fetch calls. FastAPI exposes the operational endpoints and concentrates server-side work: database connection creation, aggregation, Vanna initialization, SQL validation, CLIP model loading, ChromaDB collection initialization, and response formatting. PostgreSQL compatible storage retains business records, while ChromaDB holds semantic vectors. OpenRouter provides the OpenAI-compatible endpoint used by the Vanna chat layer.')
    normal_paragraph(doc, 'Two AI paths share the backend but remain distinct. The natural-language path receives a question, calls Vanna to create SQL, validates the SQL, opens a read-only-preferred database connection, and streams status, SQL, and result events back to the browser. The visual path receives text or a base64 image, produces a normalized CLIP embedding, queries a ChromaDB collection, retrieves matching style identifiers, and then resolves those identifiers through finished_goods. Keeping the final product lookup relational avoids using unstructured vector metadata as the sole business record.')
    rows = [
        ('Browser', 'React, React Router, Tailwind, Recharts', 'Displays dashboard, catalog, chat-like query interface, image search, authentication forms, and fallback messages.'),
        ('Frontend service layer', 'Fetch and SSE stream reader', 'Calls API routes, parses events, exposes data to pages, and handles backend failures.'),
        ('FastAPI service', 'Python endpoint layer', 'Exposes health, stats, products, ask, and search-image routes; shapes data and applies controls.'),
        ('NL-to-SQL service', 'Vanna, OpenRouter, ChromaDB', 'Uses schema, documentation, and example pairs to produce domain-specific PostgreSQL statements.'),
        ('Vision service', 'CLIP, PyTorch, ChromaDB', 'Creates text or image embeddings and retrieves closest garment style identifiers.'),
        ('Operational database', 'Supabase PostgreSQL via pg8000', 'Stores normalized garment, partner, technical, order, and invoice entities.'),
        ('Delivery layer', 'Docker, Nginx, GitHub Actions', 'Builds frontend/backend images, serves static UI, and runs source/build checks.')
    ]
    add_table(doc, ['Layer', 'Implementation', 'Responsibility'], rows, [1.25, 2.0, 3.25], caption='Table 4.1  Component responsibilities', font_size=8.8)
    add_caption(doc, 'Figure 4.1  Logical architecture: browser pages call FastAPI; the API coordinates relational data, AI query generation, and vector retrieval.')
    add_heading(doc, '4.2 Data model', 2)
    normal_paragraph(doc, 'The schema contains six principal tables. suppliers records the manufacturing-vendor identity, country, contact, lead time, and rating. buyers records customer identity, country, and category. finished_goods is the central product catalog, keyed by style_number. It records commercial and descriptive attributes including style name, category, fabric, GSM, colour, print, season, brand, supplier, cost, selling price, and image URL. tech_packs enrich a style with fabric details, construction, and wash instructions.')
    normal_paragraph(doc, 'sales_orders represents a commercial demand record with order number, buyer, style number, quantity, unit price, shipment date, and status. sales_invoices references a sales order and records amount, currency, and payment status. The schema’s relationships support the most useful questions in the project: which buyer ordered a style, how many units were ordered, whether payment is pending, and what technical or supplier attributes describe the product.')
    rows = [
        ('suppliers', 'supplier_id', 'company_name, country, contact, lead_time_days, rating', 'Supplier master data'),
        ('buyers', 'buyer_id', 'company_name, country, buyer_category', 'Buyer master data'),
        ('finished_goods', 'style_number', 'style_name, category, fabric, gsm, colour, pricing, image_url', 'Garment catalog and commercial attributes'),
        ('tech_packs', 'tech_pack_id', 'style_number, fabric_details, construction, wash_instructions', 'Technical style instructions'),
        ('sales_orders', 'order_number', 'buyer, style_number, quantity, unit_price, shipment_date, status', 'Sales and shipment record'),
        ('sales_invoices', 'invoice_number', 'sales_order, amount, currency, payment_status', 'Order settlement record')
    ]
    add_table(doc, ['Entity', 'Primary key', 'Selected attributes', 'Business purpose'], rows, [1.15, 1.15, 2.55, 1.65], caption='Table 4.2  Core entity relationships', font_size=8.5)
    add_heading(doc, '4.3 API design', 2)
    normal_paragraph(doc, 'The backend publishes a compact REST-oriented contract. The root health route reports service status. /api/stats performs aggregate database queries and returns a dashboard DTO containing counts, chart data, recent orders, and activity feed entries. /api/products returns all finished-goods records ordered by style number. /api/ask accepts a JSON body with a question and returns a server-sent event stream rather than a single blocking response. /api/search-image accepts either a text query or base64 image and returns ranked product objects.')
    rows = [
        ('GET', '/', 'Service health response', 'Returns status, message, and service identifier.'),
        ('GET', '/api/stats', 'Dashboard DTO', 'Counts catalog, suppliers, buyers, orders, revenue; includes chart and recent order data.'),
        ('GET', '/api/products', 'Product list', 'Returns finished-goods rows and a count.'),
        ('POST', '/api/ask', 'SSE stream', 'Accepts a question; streams status, generated SQL, result, or error events.'),
        ('POST', '/api/search-image', 'Ranked products', 'Accepts text_query or image_base64; returns up to eight semantic matches.')
    ]
    add_table(doc, ['Method', 'Route', 'Response type', 'Purpose'], rows, [0.6, 1.55, 1.35, 3.0], caption='Table 4.3  API contract summary', font_size=8.8)
    add_heading(doc, '4.4 Request and data flow', 2)
    normal_paragraph(doc, 'A typical dashboard request begins when the Dashboard component calls /api/stats. The backend executes fixed aggregation queries, converts Decimal and date-like values to JSON-compatible values, and returns a shaped response. The UI maps that response into metric cards, charts, a recent-order table, and activity notifications. If the fetch fails, the component falls back to values from mockData.js. The Finished Goods and Product Search pages use the same pattern: request live records first, map snake_case database fields into camelCase UI properties, and use mock goods if a live call fails.')
    normal_paragraph(doc, 'For a natural-language request, the UI sends the question through a centralized service helper. The browser reads the response stream and separates status, SQL, result, and error events. The backend calls Vanna in a worker thread, validates the statement, runs it with a five-second timeout, and returns JSON-serialized rows. This separation makes the UI responsive while model generation and database work occur on the server. It also leaves a useful audit boundary: the generated SQL is visible to the user before the result is displayed.')
    normal_paragraph(doc, 'For a semantic visual request, the browser either reads an uploaded image as base64 or accepts a typed query. The service selects CLIP’s vision encoder for images or text encoder for descriptions, normalizes the feature vector, queries a cosine-distance ChromaDB collection, and maps the matched ids to database products. The API converts the distance to a clamped similarity percentage for display. This percentage is a UI-facing retrieval score, not a calibrated measure of garment equivalence.')
    add_heading(doc, '4.5 Design decisions and trade-offs', 2)
    normal_paragraph(doc, 'The design favors understandable components over a large abstraction framework. Direct SQL is used for the small number of fixed dashboard queries, which keeps the aggregation logic visible. A separate run_sql helper manages connection lifecycle, execution, type conversion, statement timeout, and optional validation. The system initializes large models lazily and protects initialization with locks to avoid duplicate loads. This is practical for a project deployment, although a scalable production environment would move heavy inference to dedicated workers or a managed model service.')
    normal_paragraph(doc, 'The use of cached embeddings avoids downloading all garment images and computing visual vectors during every search. The included cache contains 1,000 vectors with 512 dimensions, which aligns with the chosen CLIP embedding space. The precompute script can refresh this cache by reading catalog items, downloading images concurrently, encoding them, and falling back to text-derived features if image processing fails. This offers predictable startup behavior at the cost of requiring an explicit refresh process when catalog images change.')


def chapter_5(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 5  IMPLEMENTATION', 1)
    add_heading(doc, '5.1 Frontend implementation', 2)
    normal_paragraph(doc, 'The frontend is a Vite-based React application. The entry point wraps App in React StrictMode and loads the shared stylesheet. App defines public routes for login and signup, then places the principal pages inside a ProtectedRoute and shared Layout. The authentication context stores the current user in browser localStorage and provides login, signup, logout, and profile-update actions. This is appropriate for a demo but is not a production authentication scheme because passwords and sessions must not be managed in localStorage in a real deployment.')
    normal_paragraph(doc, 'Layout supplies the navigation shell: Dashboard, Natural Language Query, Product Search, Image Search, and Finished Goods Explorer. It also loads activity items from the stats route for notifications. The page layout uses Tailwind CSS utilities and a custom design system in index.css for card surfaces, gradients, buttons, inputs, badges, responsive grids, and hover states. React Router keeps each capability addressable without reloading the application.')
    normal_paragraph(doc, 'The dashboard combines five summary cards with an order-trend chart, a category chart, recent orders, and an activity feed. The component requests live stats once on load, then updates its state arrays if fields are present. If a live call fails, it uses mock data that mirrors the same structure. The design makes the source of data visible through a live Supabase or demo-data indicator rather than silently replacing operational data.')
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    try:
        p.add_run().add_picture(str(ASSETS / 'dashboard_preview.png'), width=Inches(6.35))
    except Exception:
        pass
    add_caption(doc, 'Figure 5.1  Dashboard preview from the implemented Vanguard AI ERP frontend')
    add_heading(doc, '5.2 Catalog and structured search implementation', 2)
    normal_paragraph(doc, 'ProductSearch fetches finished-goods data and maps database-style field names such as style_number and selling_price into UI-friendly camelCase properties. It derives filter options dynamically from live records where possible and supports category, fabric, GSM range, supplier, buyer, print, colour, and season filters. A memoized filtering function combines the text query and all active filters to keep the product-grid update logic clear. FinishedGoods offers a complementary, compact explorer with text search, category and season filters, sorting, pagination, and cards that display style, fabric, GSM, supplier, price, and category badges.')
    normal_paragraph(doc, 'Both pages handle the practical case where a database is not configured. If /api/products does not respond successfully, they load mock goods and display an offline or demo status. This pattern supports project evaluation, but it also makes the boundary between sample records and live business facts explicit. In a production system, a stronger approach would centralize connection state, cache last-known data carefully, and restrict write-capable pages during degraded operation.')
    add_heading(doc, '5.3 Natural language query implementation', 2)
    normal_paragraph(doc, 'NLQuery provides a chat-like interaction with suggested questions that target the real schema. The page uses askQuestion from the frontend service layer. That helper posts a question to /api/ask, obtains a ReadableStream reader, normalizes newline delimiters, separates SSE blocks, and exposes status messages and final results. The page creates a user message immediately, displays progress while the request runs, then appends an AI message with the result count, generated SQL, and data table. It also opens the SQL block by default to make the execution path inspectable.')
    normal_paragraph(doc, 'If the request cannot reach the API, the page activates a Smart Demo Mode with simulated analysis steps and responses from local sample conversations. It can also demonstrate a security violation for a known unsafe input. The fallback improves a viva presentation because the page remains explainable without credentials. It should not be interpreted as proof that an LLM generated SQL or that a security control executed during the fallback path.')
    add_heading(doc, '5.4 Backend implementation', 2)
    normal_paragraph(doc, 'The backend uses FastAPI and reads settings from environment variables with python-dotenv. get_db_connection creates a pg8000 connection with SSL enabled and can switch to a separately configured read-only user. A startup check attempts a database connection and logs a warning rather than terminating the process if configuration is unavailable. The code initializes Vanna on a background daemon thread. Training includes project DDL, business notes, and sample question-SQL pairs, which gives the generation process direct knowledge of the allowed tables and business-language conventions.')
    normal_paragraph(doc, 'The get_stats route executes fixed queries for finished-goods count, distinct suppliers, buyer count, revenue, order count, category totals, recent orders, and monthly order trends. The helper run_sql executes statements, optionally validates dynamic SQL, applies a five-second statement timeout, maps bytes, dates, and Decimal values into JSON-safe forms, and always closes the connection. The fixed routes rely on source-controlled SQL; the dynamic route invokes validation before execution.')
    add_heading(doc, '5.5 SQL sandbox implementation', 2)
    normal_paragraph(doc, 'validate_sql_query is the critical policy function for generated SQL. It trims whitespace, rejects empty input, removes single-line and block comments, replaces string literals for structural inspection, requires the query to begin with SELECT or WITH, rejects semicolons before a single trailing terminator, and scans for forbidden tokens. The forbidden list includes insert, update, delete, drop, alter, truncate, create, replace, grant, revoke, schema, database, into, information_schema, copy, and pg_ prefixes. The policy rejects data-mutating SQL as well as common catalog reconnaissance and multi-statement patterns.')
    rows = [
        ('Read-only entry', 'Only SELECT or WITH may begin a dynamic query.', 'Prevents model output from directly starting with DDL or DML.'),
        ('Comment removal', 'Line and block comments are removed before structural checks.', 'Reduces simple filter-bypass attempts using comments.'),
        ('Single statement', 'Semicolons inside the executable statement are rejected.', 'Blocks stacked statements and piggybacked commands.'),
        ('Forbidden tokens', 'DML, DDL, privileges, copy, catalog access, and pg_ references are denied.', 'Limits destructive operations and basic database fingerprinting.'),
        ('Result bound', 'A LIMIT 100 clause is added when the dynamic query lacks a limit.', 'Constrains large result sets.'),
        ('Timeout', 'SET statement_timeout = 5000 is attempted per execution.', 'Constrains excessive query duration.'),
        ('Read-only account', 'Configuration supports dedicated dynamic-query credentials.', 'Provides a database-level least-privilege boundary.')
    ]
    add_table(doc, ['Control', 'Implementation', 'Purpose'], rows, [1.2, 3.2, 1.85], caption='Table 5.1  SQL sandbox rules', font_size=8.6)
    add_heading(doc, '5.6 Semantic search implementation', 2)
    normal_paragraph(doc, 'The image-search endpoint loads CLIP lazily on first use. It chooses CUDA when available and otherwise uses CPU. It encodes an uploaded image through the vision model or a text description through the text model, applies the respective projection layer, normalizes the feature, and converts it to a Python list. The persistent ChromaDB collection is initialized on demand with cosine distance. If empty, it loads ids and embeddings from garment_embeddings.json. The backend then queries for eight nearest entries and retrieves the corresponding records from finished_goods.')
    normal_paragraph(doc, 'The offline preprocessing utility reads style metadata and image URLs from the catalog, downloads images with a bounded timeout using a thread pool, loads CLIP, calculates normalized image vectors, and uses text feature extraction when an image cannot be processed. The resulting JSON cache separates expensive embedding construction from query-time search. The cache bundled with the project contains 1,000 512-dimensional vectors, making it a realistic asset rather than an empty placeholder.')
    add_heading(doc, '5.7 Deployment and CI configuration', 2)
    normal_paragraph(doc, 'docker-compose.yml defines two services. The backend service exposes port 8000, reads backend environment variables, and mounts the backend directory. The frontend service exposes port 5173 mapped to Nginx port 80, reads frontend variables, and waits on the backend service. The backend Dockerfile starts from Python 3.12 slim, installs system build dependencies, installs requirements, pre-downloads the CLIP model, and launches Uvicorn. The frontend Dockerfile uses a Node 20 build stage to run a Vite production build, then serves the resulting static files through Nginx Alpine.')
    normal_paragraph(doc, 'The GitHub Actions workflow separates backend and frontend checks. The backend job installs core dependencies, compiles main.py, verifies required endpoint names through an AST check, and confirms key requirement entries. The frontend job performs npm ci and npm run build with a configured API URL, then uploads the built distribution. An integration job verifies expected project files, checks the embedding asset size, validates Docker Compose configuration, and summarizes the result. These checks are useful project hygiene, although they do not replace integration tests against a real database and model provider.')


def chapter_6(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 6  VERIFICATION AND EVALUATION', 1)
    add_heading(doc, '6.1 Verification approach', 2)
    normal_paragraph(doc, 'The verification approach for this report distinguishes source-level evidence, supplied interface evidence, and runtime-dependent behavior. Source-level evidence verifies that routes, data structures, validation logic, container files, and CI definitions exist in the repository. The supplied dashboard preview verifies the intended visual presentation of the frontend. Runtime-dependent behavior includes successful Supabase connections, OpenRouter generation, CLIP inference, vector retrieval quality, and returned business records. These require a configured environment and are therefore described as capabilities with test cases rather than claimed as independently measured outcomes in this report.')
    normal_paragraph(doc, 'This distinction is important for an AI-enabled project. A good report should not treat a static code path as proof of model accuracy, and it should not treat a polished mock-data screen as proof of live operations. The current verification evidence supports that the system has explicit routes, controls, fallbacks, and deployment hooks. A deployment team would extend this with automated endpoint tests, database fixtures, model-evaluation sets, security testing, and logs from controlled runs.')
    add_heading(doc, '6.2 Verification matrix', 2)
    rows = [
        ('V-01', 'Routing and access', 'Inspect App routes and ProtectedRoute wrapper.', 'Routes exist for login, signup, dashboard, query, searches, and finished goods; main routes require a local user.'),
        ('V-02', 'Dashboard contract', 'Inspect Dashboard fetch and /api/stats response composition.', 'Dashboard has a live request path and mock fallback with cards, charts, recent orders, and activities.'),
        ('V-03', 'Catalog filtering', 'Inspect ProductSearch and FinishedGoods filter logic.', 'Text filters, faceted selection, sorting, and pagination are implemented in the client.'),
        ('V-04', 'NL-to-SQL flow', 'Trace askQuestion, /api/ask, Vanna call, and SSE events.', 'Question-to-SQL route streams status, SQL, result, or error data to the UI.'),
        ('V-05', 'Read-only safety', 'Review validate_sql_query and run_sql.', 'Generated SQL has explicit entry, token, statement, limit, and timeout controls.'),
        ('V-06', 'Semantic lookup', 'Trace CLIP encoding, Chroma collection, cache load, and product resolution.', 'Text/image input can be converted to a vector and mapped back to finished-goods records.'),
        ('V-07', 'Deployment definitions', 'Review Dockerfiles, Compose file, and CI workflow.', 'Two service containers and source/build checks are defined.'),
        ('V-08', 'Demo resilience', 'Review fallback paths in UI pages.', 'Dashboard, catalog pages, NL query, and image search provide explicit demo behavior when live dependencies fail.')
    ]
    add_table(doc, ['ID', 'Area', 'Method', 'Repository evidence'], rows, [0.55, 1.25, 2.15, 2.3], caption='Table 6.1  Verification matrix', font_size=8.3)
    add_heading(doc, '6.3 Test scenarios for a configured environment', 2)
    rows = [
        ('T-01', 'Health route', 'Start backend and issue GET /.', 'HTTP success with service name and status.'),
        ('T-02', 'Live dashboard', 'Configure database; open dashboard.', 'Counts and charts render from /api/stats; UI shows live indicator.'),
        ('T-03', 'Product filtering', 'Load products; apply fabric, supplier, and GSM filters.', 'Grid contains only records matching all selected conditions.'),
        ('T-04', 'Valid business question', 'Ask for unpaid invoices.', 'SSE displays progress, SQL, and a bounded table of pending/overdue invoice records.'),
        ('T-05', 'Destructive SQL attempt', 'Submit a question designed to produce DROP/DELETE or stacked SQL.', 'Validation rejects the statement before database execution.'),
        ('T-06', 'Catalog reconnaissance attempt', 'Attempt information_schema or pg_catalog query.', 'Validation rejects forbidden catalog terms/prefixes.'),
        ('T-07', 'Text semantic search', 'Search a descriptive phrase such as blue cotton shirt.', 'API returns at most eight ranked product records.'),
        ('T-08', 'Image semantic search', 'Upload a valid garment image.', 'API produces a vision embedding and returns ranked matches.'),
        ('T-09', 'Offline demo', 'Stop API or use invalid URL.', 'Page declares demo state and remains navigable with mock data.'),
        ('T-10', 'Container startup', 'Run docker compose up --build with valid environment files.', 'Frontend and backend containers start on documented ports.')
    ]
    add_table(doc, ['ID', 'Scenario', 'Procedure', 'Expected result'], rows, [0.55, 1.2, 2.5, 2.0], caption='Table 6.2  Suggested execution test cases', font_size=8.15)
    add_heading(doc, '6.4 Security-oriented test design', 2)
    normal_paragraph(doc, 'The natural-language feature requires targeted negative testing because its model output becomes executable database input. Tests should cover direct destructive words, variants with comments, mixed case, string literals, semicolon-separated payloads, data-definition commands, privilege changes, COPY, schema and database manipulation, information_schema, and pg_ catalog terms. Tests should also exercise valid queries using CTEs, quoted text values, trailing semicolons, and existing LIMIT clauses so that the guard does not unnecessarily reject supported read-only analytics.')
    normal_paragraph(doc, 'The result-bound rule deserves specific validation. A SELECT without LIMIT should receive LIMIT 100 before execution. A query with an existing limit should preserve the author-provided bounded result. A five-second statement timeout should be observable for a deliberately expensive but otherwise allowed test query in a safe test database. Finally, a separate database role should be verified by attempting a prohibited write through the dynamic-query connection; database permissions should reject it even if an application-layer control were bypassed.')
    add_heading(doc, '6.5 Evaluation criteria for semantic search', 2)
    normal_paragraph(doc, 'The project uses nearest-neighbour retrieval, so evaluation should move beyond whether the UI returns results. A curated evaluation set can contain garment reference images and text descriptions with reviewer-labelled relevant catalog styles. Precision at k, recall at k, and qualitative reviewer judgement can then compare results for categories, colours, patterns, and broad silhouettes. The test set should include difficult pairs such as visually similar garments from different categories and product images with noisy backgrounds.')
    normal_paragraph(doc, 'Embedding freshness also matters. Since the system uses a local JSON cache, a product added to the relational catalog will not participate in semantic retrieval until its embedding is generated and loaded. A production evaluation should record the model version, cache-generation date, number of vectors, failed downloads, text fallbacks, and collection count. This will make retrieval behavior reproducible and help users understand why a recently added product may not appear.')
    add_heading(doc, '6.6 Interpretation of current evidence', 2)
    normal_paragraph(doc, 'The reviewed source demonstrates a complete project structure: user pages, service functions, API routes, a relational schema, a nonempty embedding cache, deployment descriptors, and CI definitions. The UI contains meaningful fallback behavior rather than a single static screen. The backend contains a substantive SQL validation layer rather than relying only on prompt wording. These are strong indicators of a functioning project architecture.')
    normal_paragraph(doc, 'At the same time, the current report does not convert implementation intent into unsupported claims about live throughput, query accuracy, retrieval precision, uptime, or security certification. Those outcomes depend on configuration, data, model-provider behavior, and test execution. Presenting that boundary clearly makes the project more credible in an academic viva and gives a future implementation team a useful evaluation plan.')


def chapter_7(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 7  RESULTS AND USER WORKFLOW', 1)
    add_heading(doc, '7.1 Dashboard and catalog workflow', 2)
    normal_paragraph(doc, 'The dashboard is designed as the entry point for an administrator or business user. Its cards summarize finished goods, suppliers, buyers, orders, and revenue. Two visualizations present order trend and category-level data. A recent-orders list and activity feed provide record-level context so that the page does not become only a collection of totals. The visual hierarchy is deliberately familiar: a persistent sidebar for feature navigation, a clean top bar for the current page and account actions, and a responsive main area for information.')
    normal_paragraph(doc, 'A user who needs a particular garment can move to Product Search or Finished Goods Explorer. Product Search exposes a broad filter set and a clear-all action for exploratory research. Finished Goods Explorer offers a more concise grid with sorting and pagination. The two views do not compete; one supports detailed faceted filtering, while the other supports fast catalog browsing. Both display garment metadata beside an image, which is appropriate for an apparel domain where product recognition depends on visual and descriptive cues.')
    add_heading(doc, '7.2 Natural language query workflow', 2)
    normal_paragraph(doc, 'The query workflow begins with a plain-language question. The interface provides suggested examples to guide users toward realistic requests such as order status, unpaid invoices, buyer totals, supplier ratings, or technical-pack details. The backend reports progress events so the user sees that the request is being analyzed, translated, and executed. When the server returns SQL, the client can show it alongside the results. This transparency helps a reviewer trace the connection between the original question and the table of data.')
    normal_paragraph(doc, 'The backend’s confidence display should be interpreted as a heuristic derived from Vanna’s similar-question distance logic, not as a probabilistic guarantee of correctness. The operational safeguard is not the confidence number. It is the validation and least-privilege boundary that stops unsafe statements from reaching the operational database. Users should still review a material query result and, for important decisions, reconcile it with authoritative reports or source records.')
    add_heading(doc, '7.3 Visual and semantic search workflow', 2)
    normal_paragraph(doc, 'The image search page accepts two forms of input. A user can type a descriptive phrase such as a colour, garment type, fabric, or season cue. Alternatively, the user can upload an image through a drag-and-drop or file-browse control. The browser encodes the uploaded file as a data URL and sends it with a JSON request. The server performs the embedding and returns the ranked catalog items. Result cards show the style name, style number, category, fabric, price, supplier, GSM, and a displayed similarity percentage.')
    normal_paragraph(doc, 'This feature supports discovery rather than a definitive product-identification workflow. The similarity score is a compact transformation of the ChromaDB cosine distance and is clamped for a clear visual display. It should guide a user toward records to inspect, not automatically determine compliance, pricing, supplier selection, or design equivalence. The design remains grounded in the finished-goods record: users can see the item identifiers and descriptive fields that explain what a match represents.')
    add_heading(doc, '7.4 Offline demonstration workflow', 2)
    normal_paragraph(doc, 'The project contains a strong demonstration path for academic presentation. The documented quick-start path launches only the frontend and uses admin@vanguard.com with the password admin123. Dashboard cards, charts, product lists, natural-language conversations, and image-search responses have local fallback data. The screens label their state as demo or offline data when applicable. This enables a stable presentation even if a database, model key, or network connection is unavailable during a viva.')
    normal_paragraph(doc, 'The same convenience has a governance implication: evaluators should distinguish client-side demonstration authentication from a deployed identity system and mock answers from live AI calls. The report’s wording and the UI labels make that distinction explicit. This is an example of good project communication: the demo proves navigation and interaction design, while live evidence should be used to prove integration and data behavior.')
    rows = [
        ('Open dashboard', 'Dashboard', 'Operational overview and navigation', 'Uses /api/stats when available; mock dashboard otherwise.'),
        ('Find a style', 'Product Search', 'Filter by garment attributes', 'Uses /api/products then client-side combined filtering.'),
        ('Browse catalog', 'Finished Goods', 'Quick search, sort, pagination', 'Uses /api/products with fallback mock product cards.'),
        ('Ask a business question', 'NL Query', 'Generated SQL and result table', 'Uses SSE from /api/ask or an explicit Smart Demo Mode.'),
        ('Find visual alternatives', 'Image Search', 'Text/image semantic retrieval', 'Uses /api/search-image or demo simulation.'),
        ('Check service', 'Health route', 'Basic runtime confirmation', 'Returns FastAPI health data at root route.')
    ]
    add_table(doc, ['User action', 'Feature', 'User value', 'Implementation evidence'], rows, [1.15, 1.25, 2.05, 2.15], caption='Table 7.1  User workflow evidence', font_size=8.4)
    add_heading(doc, '7.5 Demonstration sequence for presentation', 2)
    normal_paragraph(doc, 'A focused demonstration can begin on the dashboard, explain the garment-specific data model, and point out the demo or live indicator. Next, open Product Search and apply a fabric or colour filter. Then open Finished Goods to show the alternate browse-and-sort experience. Move to Natural Language Query, submit a safe business question, and point out the generated SQL and the security boundary. Finally, demonstrate Image Search with a descriptive phrase or image and explain that the results come from CLIP embeddings resolved back to catalog records. This sequence takes the audience from familiar ERP features to the AI-assisted features without making the AI appear disconnected from business data.')


def chapter_8(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 8  SECURITY, LIMITATIONS, AND RISK TREATMENT', 1)
    add_heading(doc, '8.1 Security posture', 2)
    normal_paragraph(doc, 'The strongest security contribution in the project is the explicit separation between a natural-language request and database execution. The server treats generated SQL as an untrusted artifact. It strips comments, checks the statement prefix, detects stacked queries, searches for forbidden operations, and adds result and time bounds. These controls are relevant to insecure output handling and model denial-of-service concerns in AI applications. The optional dedicated read-only user creates a second, database-enforced layer.')
    normal_paragraph(doc, 'The implementation also uses SSL context in the database connection and obtains sensitive settings from environment variables. Container definitions refer to environment files rather than embedding credentials. However, the current CORS configuration allows all origins and credentials, which is convenient during development but should be narrowed to known frontend origins in deployment. Similarly, the project needs structured audit logs, rate limiting, authentication middleware, and secret-rotation procedures before handling real enterprise data.')
    add_heading(doc, '8.2 Current limitations', 2)
    rows = [
        ('Client-side demo authentication', 'User records and passwords are stored in localStorage for demo flow.', 'Move authentication to a backend identity provider; store password hashes only; issue secure session tokens.'),
        ('Open development CORS', 'The API allows all origins, methods, headers, and credentials.', 'Restrict origins and credentials; use environment-specific CORS policy.'),
        ('No role model', 'The UI protects routes by local-user presence, not permissions.', 'Add role-based access control and endpoint authorization checks.'),
        ('Unparameterized identifier list in semantic lookup', 'Matched ids are inserted into a SQL IN clause.', 'Use parameterized queries or a safe driver-supported array binding.'),
        ('Cached embedding freshness', 'New/changed catalog items require an explicit precompute refresh.', 'Run incremental embedding jobs with versioning and monitoring.'),
        ('Model lifecycle in web process', 'CLIP loads lazily inside API process.', 'Use dedicated inference workers or a managed service under production load.'),
        ('Limited test automation', 'CI validates syntax, endpoint names, build, and structure.', 'Add unit, integration, security, and browser-based end-to-end tests.'),
        ('No audit trail', 'Question text, SQL, actor, and result metadata are not persisted.', 'Add privacy-aware audit records and monitoring dashboards.')
    ]
    add_table(doc, ['Area', 'Current state', 'Recommended treatment'], rows, [1.4, 2.5, 2.7], caption='Table 8.1  Current limitations and planned controls', font_size=8.4)
    add_heading(doc, '8.3 Data governance considerations', 2)
    normal_paragraph(doc, 'An ERP implementation must define the source of truth for each record, who may create or amend it, how conflicting values are reconciled, and how long data is retained. The current schema shows meaningful entity relationships but does not include audit fields such as created_at, updated_at, created_by, or version numbers. It also does not define unique constraints beyond primary keys, status-domain constraints, soft deletion, approval workflow, or history tables. These omissions are reasonable in a student project prototype but should be addressed before operational adoption.')
    normal_paragraph(doc, 'The AI layer creates additional governance needs. The question text may contain sensitive commercial intent. Generated SQL can reveal schema behavior. Results may contain buyer, supplier, and invoice information. A production deployment should classify this data, minimize what is sent to external model providers, document retention behavior, apply role-based output filtering, and record enough metadata to investigate unexpected queries. The existing read-only orientation is a valuable starting point but not a complete data-governance program.')
    add_heading(doc, '8.4 Risk assessment', 2)
    rows = [
        ('Incorrect generated query', 'Medium', 'Medium', 'Schema training, example SQL, visible SQL, validation gate, human review of material decisions.'),
        ('Destructive or unauthorized SQL', 'Medium', 'High', 'Read-only validation, forbidden tokens, single statement check, time bound, read-only database credentials.'),
        ('Sensitive data exposure', 'Medium', 'High', 'Future RBAC, audit logging, output controls, provider review, and environment secret management.'),
        ('Stale semantic results', 'Medium', 'Medium', 'Refresh cache, monitor precompute failures, version embeddings, mark retrieval as assistive.'),
        ('Demo mistaken for live system', 'Medium', 'Medium', 'Explicit demo-state indicators and report distinction between live and fallback behavior.'),
        ('Model service unavailable', 'Medium', 'Low to Medium', 'Offline demo, health checks, user messaging, retries, and eventual production fallback policy.'),
        ('Unbounded inference cost', 'Medium', 'Medium', 'Rate limits, quotas, request-size limits, cache reuse, and observability.'),
        ('Container/model startup delay', 'Medium', 'Low', 'Pre-download model image, readiness checks, separate workers, and measured deployment tests.')
    ]
    add_table(doc, ['Risk', 'Likelihood', 'Impact', 'Treatment'], rows, [1.55, 0.8, 0.7, 3.55], caption='Table 8.2  Project risk assessment', font_size=8.3)
    add_heading(doc, '8.5 Responsible use of AI', 2)
    normal_paragraph(doc, 'The appropriate role of AI in this system is assistive. It can reduce the friction of asking questions and browsing a visual catalog, but it should not autonomously alter the ERP, approve payment decisions, select vendors, or make quality/compliance judgments. The user should remain able to inspect inputs, generated SQL, returned rows, and product record details. By retaining structured tables and readable controls around the models, the application supports a more responsible use of AI than a design that hides all reasoning behind a chat response.')


def chapter_9(doc):
    page_break(doc)
    add_heading(doc, 'CHAPTER 9  CONCLUSION AND FUTURE WORK', 1)
    add_heading(doc, '9.1 Conclusion', 2)
    normal_paragraph(doc, 'Vanguard AI ERP demonstrates how an apparel-focused operational application can combine conventional ERP data organization with AI-assisted access. The implemented system connects a React frontend, a FastAPI service layer, a PostgreSQL-compatible relational model, schema-grounded natural language to SQL, and CLIP-based semantic product retrieval. The design keeps core business entities visible and traceable: suppliers, buyers, finished goods, tech packs, sales orders, and sales invoices remain the foundation for dashboard, catalog, query, and image-search experiences.')
    normal_paragraph(doc, 'The project’s most important engineering lesson is that AI features need explicit boundaries. Natural-language query generation becomes useful only when the generated SQL is constrained, inspected, and executed through a least-privilege route. Semantic search becomes useful when vector matches resolve back to the catalog rather than replacing structured product information. Demo fallbacks become useful when the UI identifies them honestly instead of presenting them as live transactions. These choices make the system suitable as a meaningful academic project and a credible base for extension.')
    add_heading(doc, '9.2 Future work', 2)
    rows = [
        ('Identity and authorization', 'Implement server-side authentication, role-based access control, permissions, and session management.'),
        ('Operational transactions', 'Add controlled create/update workflows for orders, invoices, inventory, and approvals with audit history.'),
        ('Reporting quality', 'Add saved reports, export options, validated metrics, dashboards by role, and date-range filters.'),
        ('AI evaluation', 'Create a labelled NL-to-SQL and visual-retrieval test set; measure accuracy, precision, recall, and failure modes.'),
        ('Observability', 'Capture structured logs, query traces, model latency, embedding jobs, errors, and security events.'),
        ('Embedding operations', 'Support scheduled/incremental re-embedding, model/version metadata, queueing, and vector-store health checks.'),
        ('Security hardening', 'Restrict CORS, parameterize all queries, apply request limits, add rate controls, secrets management, and penetration tests.'),
        ('Enterprise integration', 'Add procurement, inventory, production, finance, barcode, supplier portal, and external system connectors.')
    ]
    add_table(doc, ['Workstream', 'Next step'], rows, [1.75, 4.95], caption='Table 9.1  Future-work roadmap', font_size=8.8)
    normal_paragraph(doc, 'The next phase should begin with production foundations rather than adding more AI surface area. Secure identity, permissions, auditability, data quality, and measurable test coverage will make later intelligent features more valuable and safer. Once those foundations are present, the platform can evolve from a focused demonstration ERP into a controlled operational tool for apparel organizations.')


def references(doc):
    page_break(doc)
    add_heading(doc, 'REFERENCES', 1)
    refs = [
        '[1] Vanguard AI ERP Project Repository. README, schema.sql, backend/main.py, frontend source, Docker configuration, and CI workflow. Reviewed for this report.',
        '[2] FastAPI. “FastAPI Documentation.” https://fastapi.tiangolo.com/. Accessed for framework concepts and API conventions.',
        '[3] React. “React Documentation.” https://react.dev/. Accessed for component and state-management concepts.',
        '[4] PostgreSQL Global Development Group. “PostgreSQL Documentation.” https://www.postgresql.org/docs/. Accessed for SQL and database concepts.',
        '[5] Vanna AI. “Vanna Documentation.” https://vanna.ai/docs/. Accessed for natural language to SQL framework concepts.',
        '[6] Radford, A. et al. “Learning Transferable Visual Models From Natural Language Supervision.” Proceedings of the 38th International Conference on Machine Learning, 2021.',
        '[7] Chroma. “Chroma Documentation.” https://docs.trychroma.com/. Accessed for vector-store concepts.',
        '[8] OWASP Foundation. “OWASP Top 10 for Large Language Model Applications.” https://owasp.org/www-project-top-10-for-large-language-model-applications/. Accessed for AI application security framing.',
        '[9] Docker, Inc. “Docker Documentation.” https://docs.docker.com/. Accessed for containerization concepts.',
        '[10] GitHub. “GitHub Actions Documentation.” https://docs.github.com/actions. Accessed for continuous integration concepts.'
    ]
    for ref in refs:
        normal_paragraph(doc, ref, align=WD_ALIGN_PARAGRAPH.LEFT, after=8, first_line=0)


def appendix_a(doc):
    page_break(doc)
    add_heading(doc, 'APPENDIX A  API AND DATA DICTIONARY', 1)
    add_heading(doc, 'A.1 API event protocol for natural language queries', 2)
    normal_paragraph(doc, 'The /api/ask endpoint returns a server-sent event stream. The client-side askQuestion helper accumulates stream chunks, splits events on blank-line separators, extracts the event and data lines, then updates page state. This approach lets the UI show intermediate progress while the backend performs synchronous model generation and database work in background threads.')
    add_table(doc, ['Event', 'Payload', 'Client behavior'], [
        ('status', 'Human-readable phase message', 'Updates the loading-status text while the query runs.'),
        ('sql', 'Generated SQL text', 'Stores SQL so it can be shown in an expandable block.'),
        ('result', 'JSON containing confidence and data', 'Parses result rows and creates an AI response message.'),
        ('error', 'Human-readable failure message', 'Raises a client error and invokes the demo fallback path when appropriate.')
    ], [1.25, 2.45, 2.95], caption='Table A.1  SSE events used by the NL-to-SQL feature', font_size=8.8)
    add_heading(doc, 'A.2 Data dictionary', 2)
    rows = [
        ('suppliers', 'supplier_id', 'VARCHAR(255)', 'Primary key for supplier record.'), ('suppliers', 'company_name', 'VARCHAR(255)', 'Supplier business name.'),
        ('suppliers', 'lead_time_days', 'INTEGER', 'Expected lead time in days.'), ('suppliers', 'rating', 'NUMERIC(3,2)', 'Supplier rating.'),
        ('buyers', 'buyer_id', 'VARCHAR(255)', 'Primary key for buyer record.'), ('buyers', 'buyer_category', 'VARCHAR(255)', 'Buyer segment/category.'),
        ('finished_goods', 'style_number', 'VARCHAR(255)', 'Primary product and style identifier.'), ('finished_goods', 'style_name', 'VARCHAR(255)', 'Human-readable garment name.'),
        ('finished_goods', 'fabric', 'VARCHAR(255)', 'Fabric description.'), ('finished_goods', 'gsm', 'INTEGER', 'Fabric weight in grams per square metre.'),
        ('finished_goods', 'cost', 'NUMERIC(10,2)', 'Unit cost.'), ('finished_goods', 'selling_price', 'NUMERIC(10,2)', 'Catalog selling price.'),
        ('finished_goods', 'image_url', 'TEXT', 'Image reference used for catalog and embedding processing.'),
        ('tech_packs', 'tech_pack_id', 'VARCHAR(255)', 'Primary technical-pack identifier.'), ('tech_packs', 'style_number', 'VARCHAR(255)', 'Foreign key to finished goods.'),
        ('tech_packs', 'construction', 'TEXT', 'Garment construction detail.'), ('sales_orders', 'order_number', 'VARCHAR(255)', 'Primary order identifier.'),
        ('sales_orders', 'quantity', 'INTEGER', 'Units ordered.'), ('sales_orders', 'unit_price', 'NUMERIC(10,2)', 'Per-unit selling price.'),
        ('sales_orders', 'shipment_date', 'DATE', 'Planned/recorded shipment date.'), ('sales_orders', 'status', 'VARCHAR(50)', 'Order status such as Confirmed, Shipped, Pending, or Cancelled.'),
        ('sales_invoices', 'invoice_number', 'VARCHAR(255)', 'Primary invoice identifier.'), ('sales_invoices', 'sales_order', 'VARCHAR(255)', 'Foreign key to sales order.'),
        ('sales_invoices', 'amount', 'NUMERIC(12,2)', 'Invoice amount.'), ('sales_invoices', 'payment_status', 'VARCHAR(50)', 'Paid, Pending, Partially Paid, or Overdue.')
    ]
    add_table(doc, ['Table', 'Field', 'Type', 'Description'], rows, [1.2, 1.4, 1.3, 2.8], caption='Table A.2  Core data dictionary', font_size=7.9)
    add_heading(doc, 'A.3 Representative safe query patterns', 2)
    normal_paragraph(doc, 'The following patterns reflect the domain examples used to ground Vanna. They are illustrative read-only queries. In the live application, dynamic SQL still passes through validate_sql_query before run_sql executes it.')
    add_code(doc, [
        "SELECT invoice_number, sales_order, amount, currency, payment_status",
        "FROM sales_invoices",
        "WHERE payment_status IN ('Pending', 'Overdue')",
        "LIMIT 50;",
        "",
        "SELECT buyer, SUM(quantity * unit_price) AS total_value",
        "FROM sales_orders",
        "GROUP BY buyer",
        "ORDER BY total_value DESC",
        "LIMIT 5;"
    ])


def appendix_b(doc):
    page_break(doc)
    add_heading(doc, 'APPENDIX B  SETUP AND DEMONSTRATION GUIDE', 1)
    add_heading(doc, 'B.1 Quick demonstration mode', 2)
    normal_paragraph(doc, 'The project README documents a frontend-only demonstration path. From the frontend directory, install the JavaScript dependencies and start the Vite development server. Open the local Vite URL in a browser and sign in with the documented demo account. The application can render its dashboard, product pages, suggested natural-language conversation, and image-search fallback without configured Supabase or OpenRouter credentials. This is the fastest way to present the interface during an academic evaluation.')
    add_code(doc, [
        'cd frontend',
        'npm install',
        'npm run dev',
        '',
        'Demo credentials:',
        'Email:    admin@vanguard.com',
        'Password: admin123'
    ])
    add_heading(doc, 'B.2 Configured backend mode', 2)
    normal_paragraph(doc, 'For live data, create backend and frontend environment files using values for the OpenRouter key, Supabase connection, and API URL. The README describes the required names. Use a database that contains the schema tables and only grant the dynamic-query account read access. Before presenting live semantic search, confirm that garment_embeddings.json is compatible with the current CLIP model and that ChromaDB can create or load its local collection.')
    add_code(doc, [
        '# backend/.env',
        'OPENROUTER_API_KEY=your_key',
        'SUPABASE_DB_HOST=your_host',
        'SUPABASE_DB_NAME=postgres',
        'SUPABASE_DB_USER=your_user',
        'SUPABASE_DB_PASSWORD=your_password',
        'SUPABASE_DB_PORT=6543',
        'SUPABASE_DB_READONLY_USER=readonly_user',
        'SUPABASE_DB_READONLY_PASSWORD=readonly_password',
        '',
        '# frontend/.env',
        'VITE_API_URL=http://localhost:8000'
    ])
    add_heading(doc, 'B.3 Local development and containers', 2)
    normal_paragraph(doc, 'For local development, install backend requirements, optionally refresh embeddings, and start Uvicorn on port 8000. In a second terminal, start the frontend. For a containerized path, use Docker Compose from the project root after creating the environment files. The backend container pre-downloads the CLIP model during image build, so the first build may take longer than later starts. Confirm ports 8000 and 5173 are available before starting the services.')
    add_code(doc, [
        '# local backend',
        'cd backend',
        'pip install -r requirements.txt',
        'python precompute_embeddings.py   # optional cache refresh',
        'uvicorn main:app --reload --port 8000',
        '',
        '# project root container path',
        'docker compose up --build'
    ])
    add_heading(doc, 'B.4 Viva checklist', 2)
    bullets = [
        'Explain the six relational entities before showing AI features.',
        'Show the dashboard source state indicator: live Supabase or demo data.',
        'Use a safe natural-language question and show its generated SQL and returned table.',
        'Explain that the SQL validator permits read-only SELECT/WITH queries and adds defensive bounds.',
        'Demonstrate product filtering or semantic search and describe the role of CLIP and ChromaDB.',
        'State the difference between the offline demo path and a fully configured live deployment.',
        'Close with the future roadmap: identity, permissions, transaction workflows, evaluation, and observability.'
    ]
    for item in bullets:
        bullet(doc, item)


def setup_doc():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.72)
    sec.bottom_margin = Inches(0.68)
    sec.left_margin = Inches(0.82)
    sec.right_margin = Inches(0.72)
    sec.header_distance = Inches(0.25)
    sec.footer_distance = Inches(0.32)

    styles = doc.styles
    styles['Normal'].font.name = 'Times New Roman'
    styles['Normal']._element.rPr.rFonts.set(qn('w:ascii'), 'Times New Roman')
    styles['Normal']._element.rPr.rFonts.set(qn('w:hAnsi'), 'Times New Roman')
    styles['Normal'].font.size = Pt(11)
    for style_name, size in [('Title', 24), ('Heading 1', 15), ('Heading 2', 13), ('Heading 3', 11.5)]:
        style = styles[style_name]
        style.font.name = 'Times New Roman'
        style._element.rPr.rFonts.set(qn('w:ascii'), 'Times New Roman')
        style._element.rPr.rFonts.set(qn('w:hAnsi'), 'Times New Roman')
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
    # Header/footer
    header = sec.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.paragraph_format.space_after = Pt(0)
    add_text(hp, 'Vanguard AI ERP Project Report', size=8.5, color='000000')
    footer = sec.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.paragraph_format.space_before = Pt(0)
    add_text(fp, 'Page ', size=9)
    rr = fp.add_run()
    set_font(rr, size=9)
    add_field(rr, 'PAGE')
    return doc


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = setup_doc()
    front_title(doc)
    page_break(doc)
    declaration(doc)
    page_break(doc)
    student_certificate(doc)
    page_break(doc)
    guide_certificate(doc)
    page_break(doc)
    acknowledgments(doc)
    page_break(doc)
    abstract(doc)
    page_break(doc)
    toc(doc)
    page_break(doc)
    lists_and_abbrev(doc)
    page_break(doc)
    chapter_1(doc)
    chapter_2(doc)
    chapter_3(doc)
    chapter_4(doc)
    chapter_5(doc)
    chapter_6(doc)
    chapter_7(doc)
    chapter_8(doc)
    chapter_9(doc)
    references(doc)
    appendix_a(doc)
    appendix_b(doc)
    doc.save(OUT)
    print(f'Wrote {OUT}')


if __name__ == '__main__':
    build()
