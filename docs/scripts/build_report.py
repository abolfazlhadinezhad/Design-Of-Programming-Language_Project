"""Build and visually audit the Persian report using local fonts and MuPDF HTML.

Language execution does not depend on this script. PDF postprocessing needs
PyMuPDF; the final publication contains outlined artwork, not font software.
"""

from html import escape
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs'
BUILD = DOCS / '.build'


def main():
    import pymupdf
    for weight in ['Regular', 'Bold']:
        if not (ROOT / 'font' / f'IRANSansX-{weight}.ttf').is_file():
            raise SystemExit('Place your licensed IRANSansX Regular and Bold fonts in font/.')
    BUILD.mkdir(exist_ok=True)
    evidence = json.loads((DOCS / 'figures/verification.json').read_text(encoding='utf-8'))
    template = (DOCS / 'report-source.html').read_text(encoding='utf-8')
    titles = re.findall(r'<section class="page" data-title="([^"]+)">', template)
    fa = lambda value: str(value).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
    toc = '<table class="toc-table">' + ''.join(f'<tr><td>{escape(title)}</td><td style="width:14mm;text-align:left">{fa(i)}</td></tr>'
                                                for i, title in enumerate(titles, 1) if i >= 3) + '</table>'
    template = template.replace('{{toc}}', toc).replace('{{font_base}}', '../../font')
    template = template.replace('{{test_count}}', fa(evidence['tests']['total']))
    template = template.replace('{{python_version}}', evidence['python'])
    template = template.replace('{{date}}', fa(evidence['date_context']))

    def token(match):
        kind, path = match.group(1), match.group(2)
        if kind == 'figure':
            return '<img src="../../docs/figures/' + path + '" style="width:100%">'
        if kind == 'source':
            return '<pre>' + escape((ROOT / path).read_text(encoding='utf-8').strip()) + '</pre>'
        if kind == 'output':
            record = next(item for item in evidence['examples'] if item['command'][3:] == [path])
            return '<pre>' + escape(record['stdout'].strip()) + '</pre>'
        raise ValueError(kind)

    template = re.sub(r'\{\{(figure|source|output):([^}]+)\}\}', token, template)
    table = []
    for line in (DOCS / 'bytecode.md').read_text(encoding='utf-8').splitlines():
        if line.startswith('| `'):
            cells = [escape(cell.strip()).replace('`', '') for cell in line.strip('|').split('|')]
            table.append('<tr>' + ''.join('<td>' + cell + '</td>' for cell in cells) + '</tr>')
    template = template.replace('{{isa}}', '<table class="ltr isa"><thead><tr><th>Opcode</th><th>Purpose</th><th>Operand</th><th>Stack</th><th>Example</th></tr></thead><tbody>' + ''.join(table) + '</tbody></table>')
    assert '{{' not in template, 'Unresolved report placeholder'
    index = 0
    def footer(match):
        nonlocal index
        index += 1
        return '<footer>NITLang <span>صفحهٔ ' + fa(index) + ' از ' + fa(len(titles)) + '</span></footer></section>'
    template = re.sub(r'</section>', footer, template)
    html = BUILD / 'report.html'
    html.write_text(template, encoding='utf-8')
    css = re.search(r'<style>(.*?)</style>', template, re.S).group(1).replace('../../font/', 'font/')
    css += '.page{height:auto;padding:0;position:static}.content{display:block} img{width:100%} .toc-table td{border:0;border-bottom:1px dotted #ccd8df;padding:1.4mm 0} '
    archive = pymupdf.Archive(str(ROOT))
    source = pymupdf.open()
    layout = []
    sections = re.findall(r'<section class="page" data-title="([^"]+)">(.*?)</section>', template, re.S)
    for index, (title, body) in enumerate(sections, 1):
        body = re.sub(r'<footer>.*?</footer>', '', body, flags=re.S)
        body = body.replace('../../docs/figures/', 'docs/figures/').replace('<pre>', '<pre dir="ltr">')
        body = body.replace('<code>', '<code dir="ltr">').replace('<bdi', '<span').replace('</bdi>', '</span>')
        body = body.replace('<table class="ltr isa">', '<table class="ltr isa" dir="ltr">')
        body = re.sub(r'<table(?![^>]*dir=)', '<table dir="rtl"', body)
        # MuPDF shapes RTL text but lays out HTML table cells in source order.
        # Reverse only Persian tables; leave the explicitly LTR opcode table alone.
        def rtl_table(match):
            table = match.group(0)
            if 'dir="ltr"' in table.split('>', 1)[0]:
                return table
            def row(cells):
                values = re.findall(r'<t[dh]\b[^>]*>.*?</t[dh]>', cells.group(1), re.S)
                return '<tr>' + ''.join(reversed(values)) + '</tr>'
            return re.sub(r'<tr>(.*?)</tr>', row, table, flags=re.S)
        body = re.sub(r'<table\b.*?</table>', rtl_table, body, flags=re.S)
        page = source.new_page(width=595.276, height=841.89)
        rect = pymupdf.Rect(56.7, 56.7, 538.576, 759.2)
        spare, scale = page.insert_htmlbox(rect, '<div dir="rtl">' + body + '</div>', css=css, archive=archive, scale_low=1)
        layout.append({'page': index, 'title': title, 'spare_height_pt': round(spare, 2), 'scale': scale})
        if spare < 0:
            raise RuntimeError(f'Page {index} does not fit at its original font size: {title}')
        page.draw_line((56.7, 766), (538.576, 766), color=(0.75, 0.81, 0.85), width=0.5)
        footer_html = '<div dir="rtl" style="font-size:8.3pt;text-align:center">صفحهٔ ' + fa(index) + ' از ' + fa(len(titles)) + '</div>'
        page.insert_htmlbox(pymupdf.Rect(56.7, 772, 538.576, 796), footer_html, css=css, archive=archive, scale_low=1)
    (BUILD / 'layout.json').write_text(json.dumps(layout, ensure_ascii=False, indent=2), encoding='utf-8')
    embedded = BUILD / 'report-embedded.pdf'
    source.save(embedded, garbage=4, deflate=True)
    assert len(source) == len(titles), (len(source), len(titles))
    fonts = sorted({font[3] for page in source for font in page.get_fonts()})
    assert any('IRANSansX' in name for name in fonts), fonts
    persian_fonts = set()
    for page in source:
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    if re.search(r'[\u0600-\u06ff]', span['text']):
                        persian_fonts.add(span['font'])
    assert persian_fonts and all('IRANSansX' in name for name in persian_fonts), persian_fonts
    publication = pymupdf.open()
    for page in source:
        svg = page.get_svg_image(text_as_path=True)
        image = pymupdf.open(stream=svg.encode('utf-8'), filetype='svg')
        outlined = pymupdf.open(stream=image.convert_to_pdf(), filetype='pdf')
        target = publication.new_page(width=page.rect.width, height=page.rect.height)
        target.show_pdf_page(target.rect, outlined, 0)
        outlined.close()
        image.close()
    publication.set_metadata({'title': 'طراحی و پیاده‌سازی زبان برنامه‌نویسی آموزشی NITLang',
                              'subject': 'Persian academic project report; outlined publication copy'})
    publication.set_toc([[1, title, i] for i, title in enumerate(titles, 1)])
    output = DOCS / 'report.pdf'
    publication.save(output, garbage=4, deflate=True)
    publication.close()
    final = pymupdf.open(output)
    assert all(not page.get_fonts() for page in final), 'Embedded font program in publication PDF'
    render_dir = BUILD / 'pages'
    render_dir.mkdir(exist_ok=True)
    thumbnails = []
    qa = []
    for i, page in enumerate(final):
        pix = page.get_pixmap(matrix=pymupdf.Matrix(1.1, 1.1), alpha=False)
        pix.save(render_dir / f'page-{i + 1:02}.png')
        thumb = page.get_pixmap(matrix=pymupdf.Matrix(0.62, 0.62), alpha=False)
        thumbnails.append(thumb)
        qa.append({'page': i + 1, 'width_pt': round(page.rect.width, 2),
                   'height_pt': round(page.rect.height, 2), 'rendered': True, 'font_programs': len(page.get_fonts())})
    # Contact sheets are actual final-PDF renders, never claimed to be terminal screenshots.
    from PIL import Image, ImageDraw
    for start in range(0, len(thumbnails), 6):
        sheet = Image.new('RGB', (1140, 1120), '#d8dfe5')
        draw = ImageDraw.Draw(sheet)
        for offset, pix in enumerate(thumbnails[start:start + 6]):
            tile = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
            x, y = (offset % 3) * 380 + 5, (offset // 3) * 560 + 25
            draw.text((x, y - 20), f'Page {start + offset + 1}', fill='#162e40')
            sheet.paste(tile, (x, y))
        sheet.save(DOCS / 'figures' / f'report-review-{start // 6 + 1:02}.png')
    audit = {'page_count': len(final), 'source_fonts': fonts, 'persian_text_fonts': sorted(persian_fonts), 'publication_embedded_fonts': 0,
             'all_pages_rendered': True, 'layout_overflow_pages': [], 'pages': qa}
    (DOCS / 'figures/report-qa.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Built {output.name}: {len(final)} A4 pages, all rendered, zero embedded font programs.')


if __name__ == '__main__':
    main()
