"""Generate simple, editable SVG diagrams of the actual NITLang implementation."""

from html import escape
import json
from pathlib import Path


OUT = Path(__file__).resolve().parents[1] / 'figures'


def text(x, y, value, size=22, anchor='middle'):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}">{escape(value)}</text>'


def box(x, y, w, h, *lines):
    result = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="#f4f7fa" stroke="#254761" stroke-width="2"/>'
    first = y + h / 2 - (len(lines) - 1) * 15 + 7
    return result + ''.join(text(x + w / 2, first + i * 30, line, 20) for i, line in enumerate(lines))


def arrow(*points):
    return '<polyline points="' + ' '.join(f'{x},{y}' for x, y in points) + '" fill="none" stroke="#52687a" stroke-width="2" marker-end="url(#arrow)"/>'


def save(name, title, parts, height=400):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="' + str(height) + '" viewBox="0 0 960 ' + str(height) + '">'
           '<title>' + escape(title) + '</title><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#52687a"/></marker></defs>'
           '<g font-family="Arial, sans-serif" fill="#18364c">' + ''.join(parts) + '</g></svg>')
    (OUT / name).write_text(svg, encoding='utf-8')


def main():
    OUT.mkdir(exist_ok=True)
    parts = []
    for i, label in enumerate(['Source', 'Lexer / Parser', 'Surface AST', 'Desugarer', 'Core AST', 'Type Checker']):
        x = 15 + i * 158
        parts.append(box(x, 35, 140, 65, label))
        if i < 5:
            parts.append(arrow((x + 140, 67), (x + 158, 67)))
    parts += [arrow((875, 100), (875, 155), (210, 155), (210, 215)),
              arrow((875, 155), (540, 155), (540, 215)),
              box(95, 215, 230, 70, 'Tree-walk interpreter'), box(430, 215, 220, 70, 'Compiler'),
              box(710, 215, 220, 70, 'Bytecode'), arrow((650, 250), (710, 250)),
              box(710, 325, 220, 65, 'Stack VM'), arrow((820, 285), (820, 325)),
              box(95, 325, 230, 65, 'Program output'), arrow((210, 285), (210, 325)),
              text(520, 365, 'No interpreter fallback', 20)]
    save('01_architecture.svg', 'Shared front-end and two execution backends', parts, 415)

    save('02_environment.svg', 'Lexical scope and independent bindings', [
        box(40, 45, 370, 145, 'Global environment', 'x -> Cell A = 4', 'f -> FunctionValue'),
        box(550, 45, 370, 145, 'Block environment', 'x -> Cell B = 9', 'parent -> global'),
        arrow((550, 115), (410, 115)), text(480, 95, 'parent', 18),
        text(480, 255, 'Inside block: lookup(x) selects Cell B'),
        text(480, 310, 'After block: lookup(x) selects Cell A')], 345)
    save('03_closure.svg', 'A returned closure retains definition bindings', [
        box(35, 40, 390, 125, 'Captured definition environment', 'x -> retained parameter Cell = 5'),
        box(560, 40, 365, 125, 'Returned FunctionValue', 'body: x + y'),
        arrow((560, 105), (425, 105)), text(490, 82, 'closure', 18),
        box(560, 235, 365, 110, 'Call-local environment', 'y -> fresh Cell = 3'),
        arrow((560, 290), (230, 290), (230, 165)), text(365, 270, 'parent', 18),
        text(480, 385, 'Call parent is the captured environment; result = 8')], 415)
    save('04_memory.svg', 'Variables, locations, reference values and mutation', [
        box(30, 40, 200, 70, 'variable a'), box(350, 35, 535, 90, 'Cell A: int value = 20', '(was 10 before b := 20)'),
        arrow((230, 75), (350, 75)), box(30, 230, 200, 70, 'variable b'),
        box(350, 210, 535, 110, 'Cell B: Reference value', 'Reference.target = Cell A'),
        arrow((230, 265), (350, 265)), arrow((885, 260), (930, 260), (930, 80), (885, 80)),
        text(480, 385, 'b := 20 updates Cell A; the reference stored in Cell B stays unchanged')], 415)
    save('05_desugaring.svg', 'Exactly two selected sugars become core constructs', [
        box(25, 45, 390, 100, 'Surface For', 'for i in range(start, end)'),
        box(530, 30, 405, 140, 'Core Block + Let + While', 'cache bounds; fresh i per iteration', 'body; counter = counter + 1'),
        arrow((415, 95), (530, 95)), box(25, 250, 390, 80, 'Surface And: left and right'),
        box(530, 225, 405, 125, 'Core ConditionalExpression', '(left, right, false)'),
        arrow((415, 290), (530, 290)), text(480, 400, 'Type check all branches; execute only the selected branch')], 430)
    save('06_dispatch.svg', 'Dynamic lookup uses the actual class method table', [
        box(25, 40, 335, 100, 'Static variable binding', 'animal : Animal'),
        box(525, 35, 405, 115, 'Instance', 'actual class = Dog', 'independent field Cells'),
        arrow((360, 90), (525, 90)), box(525, 230, 405, 125, 'Dog method table', 'inherited entries + overrides', 'speak -> Dog body'),
        arrow((730, 150), (730, 230)), text(240, 285, 'bound method keeps this', 20),
        text(480, 405, 'animal.speak() selects the Dog implementation and prints Woof')], 435)
    data = json.loads((OUT / 'verification.json').read_text(encoding='utf-8'))
    parts = [text(70, 40, 'PC'), text(360, 40, 'Instruction'), text(755, 40, 'Stack before')]
    for row, item in enumerate(data['trace']):
        y = 95 + row * 42
        parts += [text(70, y, str(item['pc'])), text(360, y, item['instruction']), text(755, y, str(item['stack_before']))]
    parts.append(text(480, 415, 'Actual trace: PRINT emits 5; HALT sees an empty stack.', 20))
    save('07_vm_stack.svg', 'Actual bytecode PC and operand stack trace', parts, 445)
    print('Generated 7 editable SVG figures from the implementation and real VM trace.')


if __name__ == '__main__':
    main()
