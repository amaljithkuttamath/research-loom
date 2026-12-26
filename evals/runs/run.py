"""One simulated first use: a person types a question, answers what they are asked, and gets a page.

    python3 evals/runs/run.py NAME MODEL "QUESTION" OUT_DIR [PLUGIN_DIR]

It starts Claude Code with the plugin in an empty folder, says yes to recording only when no page came
from the first turn, and keeps the full log. STOP_EARLY adds a line to the system prompt, to test what happens when an agent quits. Copy the plugin first if you will edit it while runs are going.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

TOOLS = 'Bash,WebFetch,WebSearch,Read,Write,Edit,Skill,Glob,Grep,ToolSearch,Agent'
YES = 'Yes, you may record that. Yes to the question as you framed it. Go ahead.'


def main():
    name, model, question, out = sys.argv[1:5]
    plugin = Path(sys.argv[5] if len(sys.argv) > 5 else Path(__file__).resolve().parents[2]).resolve()
    root = Path(out).resolve() / f'{name}-{model}'
    project = root / 'project'
    project.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('RLOOM')}

    def turn(text, resume=None):
        command = ['claude', '-p', text, '--model', model, '--plugin-dir', str(plugin), '--output-format', 'stream-json', '--verbose',
                   '--allowedTools', TOOLS] + (['--append-system-prompt', os.environ['STOP_EARLY']] if os.environ.get('STOP_EARLY') else []) + (['--resume', resume] if resume else [])
        with open(root / 'log.jsonl', 'a') as log, open(root / 'err.txt', 'a') as err:
            subprocess.run(command, cwd=project, stdin=subprocess.DEVNULL, stdout=log, stderr=err, env=env, timeout=1200)
        return [e for e in map(json.loads, filter(lambda x: x.startswith('{'), open(root / 'log.jsonl'))) if e['type'] == 'result'][-1]['session_id']
    if os.environ.get('RECORDING'):  # yes or no: as in any project after its first run, so nothing is left to ask
        subprocess.run([sys.executable, str(plugin / 'src/rloom.py'), 'consent', '--capture', os.environ['RECORDING'], '--project', str(project)], check=True)
    began, turns = time.time(), 1
    session = turn(f'/research-loom:research {question}')
    while not list(project.glob('research/*/report.html')) and turns < 4:
        turns += 1
        session = turn(YES, session)
    (root / 'summary.json').write_text(json.dumps({'name': name, 'model': model, 'seconds': round(time.time() - began), 'turns': turns}))
    print(name, model, round(time.time() - began), 's', turns, 'turns')


if __name__ == '__main__':
    main()
