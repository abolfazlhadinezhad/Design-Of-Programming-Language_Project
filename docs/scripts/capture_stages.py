"""Render actual CLI transcripts into readable terminal-style PNGs for the docs."""

from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'figures' / 'demo'


def capture(name, arguments):
    result = subprocess.run([sys.executable, *arguments], cwd=ROOT,
                            capture_output=True, encoding='utf-8', check=True)
    lines = result.stdout.splitlines() + result.stderr.splitlines()
    command = '$ python ' + ' '.join(arguments)
    try:
        font = ImageFont.truetype('consola.ttf', 24)
        bold = ImageFont.truetype('consolab.ttf', 24)
    except OSError:
        font = bold = ImageFont.truetype('DejaVuSansMono.ttf', 24)
    width = max(800, int(max(font.getlength(line) for line in [command, *lines])) + 68)
    height = 118 + 31 * len(lines)
    image = Image.new('RGB', (width, height), '#152623')
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 54), fill='#233a35')
    draw.text((30, 14), 'NITLang / captured command transcript', fill='#d4e5e2', font=font)
    draw.text((30, 75), command, fill='#7ce3c8', font=bold)
    for row, line in enumerate(lines):
        draw.text((30, 108 + 31 * row), line, fill='#edf5f3', font=font)
    image.save(OUT / name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    base = ['-m', 'nitlang', 'examples/10_vm_trace.nit']
    for name, flag in [('11-lexer.png', '--lexer'), ('12-parser.png', '--parser'),
                       ('13-core.png', '--desugar'), ('14-checker.png', '--checker'),
                       ('15-bytecode.png', '--bytecode'), ('16-vm-trace.png', '--vm-trace'),
                       ('17-vm.png', '--vm')]:
        capture(name, [*base, flag])
    capture('18-lazy.png', ['-m', 'nitlang', 'examples/18_lazy.nit'])
    capture('19-interpreter.png', base)
    capture('08-tests.png', ['-m', 'unittest', 'discover', '-q'])


if __name__ == '__main__':
    main()
