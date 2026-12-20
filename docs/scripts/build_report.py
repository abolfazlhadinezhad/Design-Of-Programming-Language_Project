"""Build and visually audit the Persian report using local fonts and Chromium HTML printing.

Language execution does not depend on this script. PDF postprocessing needs
PyMuPDF; the final publication contains outlined artwork, not font software.
"""

from html import escape
import json
from pathlib import Path
import re
import shutil
import subprocess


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
    chapter = 0
    def heading(match):
        nonlocal chapter
        chapter += 1
        return match.group(1) + fa(chapter) + '. ' + match.group(2) + '</h1>'
    template = re.sub(r'(<div class="content"><h1>)(?!فهرست مطالب)(.*?)</h1>', heading, template)
    index = 0
    def footer(match):
        nonlocal index
        index += 1
        return '<footer>NITLang <span>صفحهٔ ' + fa(index) + ' از ' + fa(len(titles)) + '</span></footer></section>'
    template = re.sub(r'</section>', footer, template)
    html = BUILD / 'report.html'
    html.write_text(template, encoding='utf-8')
    candidates = [shutil.which('chrome'), shutil.which('chromium'), shutil.which('msedge'),
                  r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                  r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe']
    browser = next((str(path) for path in candidates if path and Path(path).is_file()), None)
    if browser is None:
        raise SystemExit('Install Chrome, Chromium, or Edge to print the RTL report.')
    embedded = BUILD / 'report-embedded.pdf'
    embedded.unlink(missing_ok=True)
    subprocess.run([browser, '--headless=new', '--disable-gpu', '--allow-file-access-from-files',
                    '--no-pdf-header-footer', f'--user-data-dir={BUILD / "chrome-profile"}',
                    f'--print-to-pdf={embedded}', html.as_uri()], check=True,
                   capture_output=True, timeout=120)
    source = pymupdf.open(embedded)
    assert len(source) == len(titles), (len(source), len(titles))
    # Native HTML printing handles bidirectional text; verify each section fits.
    layout = []
    for index, page in enumerate(source, 1):
        blocks = page.get_text('dict')['blocks']
        article_bottom = max((block['bbox'][3] for block in blocks
                              if block['bbox'][1] < 780), default=0)
        if article_bottom > 770:
            raise RuntimeError(f'Report content overlaps footer on page {index}: {article_bottom}')
        layout.append({'page': index, 'title': titles[index - 1],
                       'content_bottom_pt': round(article_bottom, 2)})
    (BUILD / 'layout.json').write_text(json.dumps(layout, ensure_ascii=False, indent=2), encoding='utf-8')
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
        sheet.save(BUILD / f'report-review-{start // 6 + 1:02}.png')
    audit = {'page_count': len(final), 'source_fonts': fonts, 'persian_text_fonts': sorted(persian_fonts), 'publication_embedded_fonts': 0, 'render_engine': 'Chromium',
             'all_pages_rendered': True, 'layout_overflow_pages': [], 'pages': qa}
    (DOCS / 'figures/report-qa.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Built {output.name}: {len(final)} A4 pages, all rendered, zero embedded font programs.')


if __name__ == '__main__':
    main()
