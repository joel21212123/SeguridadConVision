"""Formato PDF del informe; usa reportlab del runtime de documentos."""
import re
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer


def crear_pdf(texto, salida):
    for nombre, archivo in [('Informe', 'times.ttf'), ('InformeBold', 'timesbd.ttf')]:
        pdfmetrics.registerFont(TTFont(nombre, str(Path('C:/Windows/Fonts')/archivo)))
    cuerpo = ParagraphStyle('Cuerpo', fontName='Informe', fontSize=11.5, leading=14,
                            spaceAfter=7, splitLongWords=True)
    titulo = ParagraphStyle('Titulo', parent=cuerpo, fontName='InformeBold', fontSize=18,
                            leading=22, spaceAfter=12, keepWithNext=True)
    seccion = ParagraphStyle('Seccion', parent=cuerpo, fontName='InformeBold', fontSize=14,
                             leading=17, spaceBefore=12, spaceAfter=7, keepWithNext=True)
    celda = ParagraphStyle('Celda', parent=cuerpo, fontSize=10.5, leading=12.5, spaceAfter=0)
    encabezado = ParagraphStyle('Encabezado', parent=celda, fontName='InformeBold')
    historia = []
    lines = texto.splitlines(); i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1; continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                row = [s.strip() for s in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[:\-]+', x) for x in row): rows.append(row)
                i += 1
            data = [[Paragraph(escape(x), encabezado if j == 0 else celda) for x in row] for j, row in enumerate(rows)]
            widths = [104, 364] if len(rows[0]) == 2 else [88, 132, 132, 116]
            table = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E7E6E6')),
                ('GRID', (0, 0), (-1, -1), .4, colors.HexColor('#D9D9D9')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]))
            historia.extend([table, Spacer(1, 8)])
            continue
        if line.startswith('# '): historia.append(Paragraph(escape(line[2:]), titulo))
        elif line.startswith('## '): historia.append(Paragraph(escape(line[3:]), seccion))
        else: historia.append(Paragraph(escape(line), cuerpo))
        i += 1

    def pagina(canvas, doc):
        canvas.setFont('Informe', 9)
        canvas.drawString(72, 756, 'SeguridadConVision - Informe técnico de Fase 2')
        canvas.drawRightString(540, 36, str(doc.page))

    SimpleDocTemplate(str(salida), pagesize=letter, rightMargin=72, leftMargin=72,
                      topMargin=60, bottomMargin=54, title='Fase 2: detección y seguimiento',
                      author='Equipo SeguridadConVision').build(historia, onFirstPage=pagina, onLaterPages=pagina)
