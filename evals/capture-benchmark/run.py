"""Run the benchmark. Usage: python3 run.py OUTPUT_FOLDER [parallel runs]"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODELS = ('haiku', 'sonnet', 'opus')
LIMIT = 600
PROMPT = ('{question} Research this on the web and write a report of about 400 words to report.md in this folder. '
          'Link the sources you rely on, and include short direct quotations where useful.')


def run(job):
    out, name, question, model = job
    folder = out / f'{name}-{model}'
    if (folder / 'run.json').exists():
        return json.loads((folder / 'run.json').read_text())
    (folder / '.research-loom/capture').mkdir(parents=True, exist_ok=True)
    hook = [{'matcher': 'WebFetch|WebSearch|Read|Grep|Bash|mcp__.*', 'hooks': [
        {'type': 'command', 'command': f'python3 "{ROOT}/src/loom_capture/adapters/claude_code.py"', 'timeout': 10}]}]
    settings = out / 'settings.json'
    settings.write_text(json.dumps({'hooks': {'PostToolUse': hook, 'PostToolUseFailure': hook}}))
    started = time.time()
    try:
        done = subprocess.run(
            ['claude', '-p', PROMPT.format(question=question), '--model', model, '--settings', str(settings), '--output-format', 'json',
             '--allowedTools', 'WebSearch,WebFetch,Read,Write,Agent', '--disallowedTools', 'Bash', '--permission-mode', 'acceptEdits',
             '--strict-mcp-config'], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=LIMIT)
        (folder / 'out.json').write_text(done.stdout)
        ended = f'exit {done.returncode}'
    except subprocess.TimeoutExpired:
        ended = 'timeout'
    events = folder / '.research-loom/capture/events.jsonl'
    result = {'question': name, 'model': model, 'ended': ended, 'seconds': round(time.time() - started),
              'report': (folder / 'report.md').exists(), 'events': len(events.read_text().split('\n')) - 1 if events.exists() else 0}
    (folder / 'run.json').write_text(json.dumps(result))
    print(json.dumps(result), flush=True)
    return result


if __name__ == '__main__':
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(out, n, q, m) for n, q in json.loads((HERE / 'questions.json').read_text()).items() for m in MODELS]
    if not run(jobs[0])['events']:
        sys.exit('The first run recorded nothing: check the setup before spending more.')
    with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as pool:
        list(pool.map(run, jobs[1:]))
