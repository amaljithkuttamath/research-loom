"""Read the plan file an agent writes: sub-questions, assumptions, and which sources it treats as primary records."""
import re

from ..proof.cite import addresses

QUESTION = re.compile(r'^\s*(?:[-*+]\s+|\d+[.)]\s+|#{1,6}\s+)?\**Q(\d{1,2})\**\s*[:.)–—-]+\**\s*(\S.*)$')
HEADING = re.compile(r'^\s*(?:#{1,6}\s+(.+)|\*\*([^*]+)\*\*:?|([A-Z][\w /-]{2,40}):)\s*$')


def read(text):
    """Return {sub_questions, assumptions, primary, problems}."""
    out = {'sub_questions': [], 'assumptions': [], 'primary': [], 'problems': []}
    section, seen = '', set()
    for number, line in enumerate(text.splitlines(), 1):
        found = QUESTION.match(line)
        if found:
            name = f'Q{int(found[1])}'
            if name in seen:
                out['problems'].append(f'line {number}: {name} is used twice')
            else:
                seen.add(name)
                out['sub_questions'].append({'id': name, 'text': found[2].strip(' *')})
            continue
        heading = HEADING.match(line)
        if heading:
            section = next(g for g in heading.groups() if g).lower()
        elif 'primary' in section:
            out['primary'] += [url for *_, url in addresses(line)]
        elif 'assum' in section and re.match(r'\s*[-*+]\s+\S', line):
            out['assumptions'].append(re.sub(r'^\s*[-*+]\s+', '', line).strip())
    if text.strip() and not out['sub_questions']:
        out['problems'].append('no sub-questions found; write one per line, like "- Q1: How often does it happen?"')
    return out
