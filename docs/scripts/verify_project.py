"""Record real tests, example execution, diagnostics and a VM trace (stdlib only)."""

from datetime import date
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
FIGURES = ROOT / 'docs' / 'figures'


def command(arguments):
    result = subprocess.run([sys.executable, '-m', 'nitlang', *arguments], cwd=ROOT,
                            capture_output=True, text=True, encoding='utf-8')
    return {'command': ['python', '-m', 'nitlang', *arguments], 'exit_code': result.returncode,
            'stdout': result.stdout, 'stderr': result.stderr}


def main():
    FIGURES.mkdir(exist_ok=True)
    tests = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-v'], cwd=ROOT,
                           capture_output=True, text=True, encoding='utf-8')
    transcript = tests.stdout + tests.stderr
    (FIGURES / 'test-results.txt').write_text('$ python -m unittest discover -v\n' + transcript, encoding='utf-8')
    found = re.search(r'Ran (\d+) tests?', transcript)
    if tests.returncode or found is None:
        raise SystemExit('Test verification failed; see docs/figures/test-results.txt')
    count = int(found.group(1))
    records = []
    vm_examples = {'01_basics.nit', '09_vm.nit', '10_vm_trace.nit', '14_vm_integration.nit',
                   '15_hoare_assignment.nit', '16_hoare_loop.nit'}
    for path in sorted((ROOT / 'examples').glob('*.nit')):
        relative = path.relative_to(ROOT).as_posix()
        interpreted = command([relative])
        assert interpreted['exit_code'] == 0 and not interpreted['stderr'], interpreted
        records.append(interpreted)
        if path.name in vm_examples:
            vm = command([relative, '--vm'])
            assert vm['exit_code'] == 0 and not vm['stderr'] and vm['stdout'] == interpreted['stdout'], vm
            records.append(vm)
    listing = command(['examples/10_vm_trace.nit', '--bytecode'])
    assert listing['exit_code'] == 0 and not listing['stderr']
    (FIGURES / 'bytecode.txt').write_text(listing['stdout'], encoding='utf-8')
    diagnostics = []
    probes = [('let = 1', [], 'Syntax Error'),
              ('print("start")\nlet x:int = "wrong"', [], 'Type Error'),
              ('print(10 / 0)', ['--vm'], 'Runtime Error'),
              ('print(match 1 { _ -> 2 })', ['--vm'], 'Unsupported Feature')]
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / 'probe.nit'
        for text, flags, category in probes:
            source.write_text(text, encoding='utf-8')
            record = command([str(source), *flags])
            record['command'][3] = '<temporary-source.nit>'
            record['source'] = text
            assert record['exit_code'] == 1 and not record['stdout'] and category in record['stderr'], record
            diagnostics.append(record)

    sys.path.insert(0, str(ROOT))
    from nitlang.bytecode import disassemble
    from nitlang.compiler import Compiler
    from nitlang.vm import VirtualMachine
    from tests.support import prepare
    code = Compiler().compile(prepare((ROOT / 'examples/10_vm_trace.nit').read_text(encoding='utf-8')))
    trace, output = [], []
    VirtualMachine(output.append, lambda pc, ins, stack: trace.append(
        {'pc': pc, 'instruction': disassemble([ins])[5:], 'stack_before': list(stack)})).run(code)
    revision = None
    if (ROOT / '.git').exists():
        try:
            revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                               stderr=subprocess.DEVNULL, text=True).strip()
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass
    data = {'date_context': date.today().isoformat(), 'python': sys.version.split()[0],
            'revision_at_verification': revision,
            'tests': {'total': count, 'passed': count, 'failed': 0, 'errors': 0, 'exit_code': tests.returncode},
            'examples': records, 'diagnostics': diagnostics, 'trace': trace, 'trace_output': output}
    (FIGURES / 'verification.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    log = ['Actual subprocess output; this is text evidence, not a screenshot.\n']
    for record in records + diagnostics:
        log.extend(['$ ' + ' '.join(record['command']), 'exit=' + str(record['exit_code']),
                    'stdout:', record['stdout'].rstrip(), 'stderr:', record['stderr'].rstrip(), ''])
    (FIGURES / 'examples-output.txt').write_text('\n'.join(log), encoding='utf-8')
    print(f'{count} tests passed; {len(records)} successful example/backend runs; 4 diagnostic probes verified.')


if __name__ == '__main__':
    main()
