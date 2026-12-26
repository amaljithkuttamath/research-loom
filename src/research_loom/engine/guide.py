"""Instructions for one stage: the engine's own text, then the skill the project chose for it."""
import json
import os
from pathlib import Path
import re

from ..errors import LoomError
from ..proof.cite import FORMAT

HERE = Path(__file__).resolve()
ROOT = next((p for p in (HERE.parents[3] / 'skills', HERE.parents[1] / '_skills', HERE.parents[4]) if (p / 'research-loom').is_dir()), None)
# stage: which of the ten skills say how to do it. Names on the right are the stage names in config.json.
STAGES = {'frame': ['interview', 'narrow'], 'plan': ['search-plan'], 'answer': ['search'], 'audit': [], 'research': ['search'],
          'write': ['synthesize'], 'review': ['review'], 'check': [], 'outline': ['outline'], 'draft': ['draft']}


def setting(project, name):
    try:
        value = json.loads((Path(project) / '.research-loom' / 'config.json').read_text(encoding='utf-8'))
        return value.get(name) if isinstance(value, dict) else None
    except (OSError, ValueError):
        return None


def goal_settings(project, goal):
    goals = setting(project, 'goals')
    for held in goals if isinstance(goals, list) else []:
        if isinstance(held, dict) and held.get('id') == goal:
            return held
    raise LoomError(f'.research-loom/config.json has no goal "{goal}"')


def chosen(slot, project, goal=None):
    """Environment first, then the goal's choice, then the project's, then ours."""
    own = goal_settings(project, goal) if goal else {}
    if slot == 'search':
        try:
            branches = json.loads(os.environ['RLOOM_SEARCH_BRANCHES']) if 'RLOOM_SEARCH_BRANCHES' in os.environ else own.get('search_branches') or setting(project, 'search_branches')
            return list(dict.fromkeys(b['skill'] for b in branches or [])) or ['research-loom-search']
        except (ValueError, TypeError, KeyError):
            raise LoomError('search_branches must be a list of branches, each with a skill')
    picks = [s.get(slot) for s in (own.get('stages'), setting(project, 'stages')) if isinstance(s, dict)]
    return [os.environ.get('RLOOM_STAGE_' + slot.upper().replace('-', '_')) or next(filter(None, picks), f'research-loom-{slot}')]


def guide(stage, project='.', goal=None):
    if stage not in STAGES:
        raise LoomError(f'Stages are: {", ".join(STAGES)}')
    if ROOT is None:
        raise LoomError('The skill files are missing from this install')
    out = []
    own = ROOT / 'research-loom' / 'stages' / f'{stage}.md'
    if own.exists():
        out.append(own.read_text(encoding='utf-8').replace('{{cite_format}}', FORMAT).strip())
    for slot in STAGES[stage]:
        for name in chosen(slot, project, goal):
            if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', str(name)):
                raise LoomError(f'"{name}" is not a skill name')
            path = ROOT / name / 'SKILL.md'
            if path.exists():
                body = re.sub(r'\A---\n.*?\n---\n', '', path.read_text(encoding='utf-8'), flags=re.S).strip()
                out.append(f'---\nHow to do it, from the skill `{name}` (its files are in {path.parent}). Where it differs from the text above, the text above wins.\n\n{body}')
            else:
                out.append(f'---\nThis project chose the skill `{name}` for this stage. Load it with your skill tool. If you cannot find it, stop and tell the user.')
    return '\n\n'.join(out)
