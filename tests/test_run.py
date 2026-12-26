import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
from loom_capture.record import Ledger, find_ledger  # noqa: E402
from research_loom import cli, ops  # noqa: E402
from research_loom.engine import audit, flow, plan, run as engine  # noqa: E402
from research_loom.engine.guide import STAGES, guide  # noqa: E402
from research_loom.errors import LoomError  # noqa: E402
from research_loom.proof import cite, review  # noqa: E402
from research_loom.records import kv  # noqa: E402
from research_loom.records.store import Store  # noqa: E402
from research_loom.sources.net import Net, Response  # noqa: E402
from test_check import OTHER, PAGE, Web  # noqa: E402

HOOK = ROOT / 'src/research_loom/hooks/claude_code.py'
PLAN = '## Sub-questions\n- Q1: How many sites failed?\n- Q2: What was the weather like?\n\n## Assumptions\n- Only one season counts.\n'
GOOD = ('# Sites\n\n## Answer\nMost of the sites failed their first inspection.[^1][^2]\n\n## Q1 How many failed?\nNine of the twelve sites failed at first.[^1]\n\n'
        '## Q2 Weather\nThe spring was unusually wet in the north.[^2]\n\n[^1]: "nine of twelve sites failed the first inspection" https://a.example/x\n'
        '[^2]: "Rainfall was unusually heavy across the northern region" https://b.example/y\n')


class RunCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name).resolve()
        patch = mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 'one', 'CLAUDECODE': '1', 'CLAUDE_PROJECT_DIR': str(self.project)})
        patch.start()
        self.addCleanup(patch.stop)
        self.web = Web()

    def begin(self, plan_text=PLAN, **extra):
        state = ops.start('How many sites failed?', self.project, **extra)
        if plan_text:
            Path(state['paths']['plan']).write_text(plan_text)
        return state

    def status(self, draft=None, **extra):
        return ops.status(self.project, draft=draft, net=self.web, **extra)

    def hook(self, name='Stop', session='one', **extra):
        event = {'hook_event_name': name, 'session_id': session, 'cwd': str(self.project), **extra}
        done = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True, env={**os.environ, 'LOOM_DEBUG': '1'})
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        return json.loads(done.stdout) if done.stdout else None


class FlowTests(RunCase):
    def test_a_whole_run(self):
        state = self.begin(plan_text='')
        self.assertEqual((state['stage'], len(state['ask_user'])), ('plan', 1))
        Path(state['paths']['plan']).write_text(PLAN)
        self.assertEqual(self.status()['stage'], 'answer')
        half = GOOD.replace('## Q2 Weather\nThe spring was unusually wet in the north.[^2]\n\n', '')
        state = self.status(half)
        self.assertEqual((state['stage'], [i['kind'] for i in state['loose_ends']]), ('research', ['unanswered']))
        state = self.status(GOOD)
        self.assertEqual((state['stage'], state['may_finish'], state['loose_ends']), ('review', False, []))  # a separate reader, if there is one; the page does not wait for it
        report = ops.report(self.project, net=self.web)
        self.assertTrue(report.page.read_text().startswith('<!doctype html>'))
        self.assertIn('Assumed: Only one season counts.', report.data['header_lines'])
        self.assertFalse([x for x in report.data['header_lines'] if x.startswith(('Partial', 'Not answered'))])

    def test_pages_are_fetched_once_per_run(self):
        self.begin()
        for draft in (GOOD, GOOD + '\n', GOOD.replace('Most', 'Many')):
            self.status(draft)
        ops.report(self.project, net=self.web)
        self.assertEqual(sorted(self.web.asked), ['https://a.example/x', 'https://b.example/y'])

    def test_an_edited_sentence_keeps_its_id_and_a_new_one_does_not(self):
        self.begin()
        self.status(GOOD)
        store = Store(self.project)
        run_id = store.list_runs()[0]
        first = store.view(run_id)['Report'].popitem()[1]['claim_ids']
        self.status(GOOD.replace('The spring was unusually wet in the north.', 'The spring was unusually wet in the far north.').replace(
            'Nine of the twelve sites failed at first.', 'Completely different words stand here now instead.'))
        second = store.view(run_id)['Report'].popitem()[1]['claim_ids']
        self.assertEqual([a == b for a, b in zip(first, second)], [True, False, True])

    def test_stated_limits_and_conclusions_need_no_quote(self):
        self.begin()
        text = GOOD.replace('inspection.[^1][^2]', 'inspection and it rained. [from Q1, Q2]').replace('## Q2 Weather\n', 'Nobody could check the other sites this year. [limit]\n\n## Q2 Weather\n')
        self.assertEqual(self.status(text)['loose_ends'], [])
        view = ops.report(self.project, net=self.web).data
        self.assertEqual([(c['state'], c['from']) for c in view['claims']], [('conclusion', [2, 3, 4]), ('located', []), ('limit', []), ('located', [])])
        self.assertEqual(self.status(text.replace('Q1, Q2]', 'Q1, Q9]'))['loose_ends'][0]['kind'], 'conclusion_unresolved')

    def test_tags_do_not_hide_a_claim_without_evidence(self):
        self.begin()

        def states(line, extra=''):
            self.status(GOOD.replace('## Q2 Weather\n', line + '\n\n## Q2 Weather\n') + extra)
            return [(c['state'], c['reason']) for c in ops.report(self.project, net=self.web).data['claims']][2]
        self.assertEqual(states('A working paper reportedly finds a decline of 3 percent after a year. [limit]')[0], 'no_evidence')
        self.assertEqual(states('I could not open the working paper on the later decline. [limit]')[0], 'limit')
        self.assertEqual(states('Keine der Studien hat das bisher für kleine Betriebe untersucht. [limit]')[0], 'limit')
        self.assertEqual(states('Nine of the sites had to be inspected again later.[^1] [from Q1]')[0], 'located')
        self.assertEqual(states('So the sites are in a poor state on the whole. [from Q3]', '\n## Q3 Causes\nThe owners had saved money on every repair.\n')[0], 'conclusion_unresolved')

    def test_a_deleted_open_sentence_is_named_on_the_page(self):
        self.begin()
        self.status(GOOD.replace('## Q2', 'Every inspector was bribed by the owners.\n\n## Q2'))
        self.status(GOOD)
        self.status(GOOD + '\n')
        lines = ops.report(self.project, net=self.web).data['header_lines']
        self.assertTrue([x for x in lines if 'Every inspector was bribed' in x], lines)

    def test_old_results_do_not_show_on_a_new_wording(self):
        self.begin()
        self.status(GOOD)
        state = self.status(GOOD.replace('failed at first.[^1]', 'failed at first.'))
        self.assertIn('no_evidence', [i['kind'] for i in state['loose_ends']])
        view = ops.report(self.project, net=self.web).data
        self.assertEqual([c['state'] for c in view['claims']], ['located', 'no_evidence', 'located'])

    def review(self, **changes):
        """Answer every waiting task as a reader who is content, but for the sentences given as {first word: point}."""
        run = engine.find(self.project)
        held, out = run.store.view(run.id), []
        for task_id, task in review.pending(held, run.report).items():
            words = task['sentence']
            out.append({'task': task_id, 'points': [changes.get(words.split()[0]) or {'claim_words': words, 'status': 'covered', 'passage_words': ' '.join(task['passages'][0]['text'].split()[-6:])}]})
        return ops.submit_review('Here it is:\n' + json.dumps(out), self.project)

    def test_a_reader_questions_a_sentence_once_and_cannot_prove_one(self):
        self.begin()
        self.status(GOOD)
        self.assertIn('nine of twelve sites failed', ops.review_tasks(self.project))
        done = self.review(Nine={'claim_words': 'Nine of the twelve sites failed at first.', 'status': 'contradicted', 'passage_words': 'nine of twelve sites failed'})
        self.assertEqual((done['stored'], done['problems'], done['left']), (3, [], 0))
        state = self.status()
        self.assertEqual((state['stage'], [i['kind'] for i in state['loose_ends']]), ('write', ['review_contradicted']))
        view = ops.report(self.project, net=self.web).data
        self.assertEqual({c['state'] for c in view['claims']}, {'located'})  # an opinion changes no result
        self.assertEqual([bool(c['opinion']['concern']) for c in view['claims']], [False, True, False])
        self.assertTrue([x for x in view['header_lines'] if 'compared 3 of 3' in x and 'questions 1' in x], view['header_lines'])
        better = GOOD.replace('Nine of the twelve sites failed at first', 'Nine of twelve sites failed the first inspection')
        self.assertEqual(self.status(better)['stage'], 'review')
        self.assertEqual(ops.review_tasks(self.project).count('## Task'), 1)  # only what changed
        self.review()
        self.assertEqual(self.status()['stage'], 'check')

    def test_a_reader_cannot_make_the_run_go_on_for_ever(self):
        self.begin()
        for n in range(6):
            state = self.status(GOOD.replace('Nine of the twelve sites', 'Nine of the twelve sites' + ' again' * n))
            if state['stage'] == 'check':
                break
            self.review(Nine={'claim_words': 'Nine', 'status': 'not_covered'})
        self.assertEqual((state['stage'], n), ('check', 2))

    def test_what_a_reader_says_is_checked(self):
        task = {'sentence': 'Costs rose by 40% in 2020.', 'passages': [{'text': 'Costs rose by 40% overall.'}]}
        def judge(*points):
            return review.judge(task, [dict(zip(('claim_words', 'status', 'passage_words'), p)) for p in points])
        self.assertEqual(judge(('Costs rose by 40%', 'covered', 'Costs rose by 40%'), ('in 2020', 'not_covered', ''))[0], 'partly')
        value, notes, _ = judge(('Costs rose by 40%', 'covered', 'Costs rose by 40%'))
        self.assertEqual((value, notes), ('partly', ['The reviewer did not address: 2020']))
        self.assertEqual(judge(('Costs rose by 40%', 'covered', 'Costs rose by 40%'), ('in 2020', 'naming', ''))[0], 'covered')
        for wrong in (('in 2020', 'naming', ''), ('Prices rose', 'covered', 'Costs rose'), ('Costs rose', 'covered', 'Prices rose'), ('Costs rose', 'contradicted', ''), ('Costs rose', 'proven', 'Costs')):
            with self.assertRaises(ValueError):
                judge(wrong)
        with self.assertRaises(ValueError):
            review.judge(task, [])
        with self.assertRaises(LoomError):
            review.submit(None, '', {}, {}, 'I found nothing wrong.')

    def test_an_answer_mostly_without_quotes_is_sent_back(self):
        self.begin()
        thin = GOOD.replace('Most of the sites failed their first inspection.[^1][^2]', 'Most sites failed. [from Q1] The spring was wet. [from Q2] Both held at once. [from Q1, Q2]')
        self.assertIn('answer_unquoted', [i['kind'] for i in self.status(thin)['loose_ends']])
        fair = thin.replace('Most sites failed. [from Q1]', 'Most sites failed.[^1]').replace('was wet. [from Q2]', 'was wet.[^2]')
        self.assertNotIn('answer_unquoted', [i['kind'] for i in self.status(fair)['loose_ends']])

    def test_rounds_end_even_if_nothing_improves(self):
        self.begin()
        bad, stages = '# T\n\n## Answer\nA sentence with no evidence stands here number {}.\n', []
        for n in range(12):
            stages.append(self.status(bad.format('x' * (n + 1)))['stage'])
        self.assertEqual(stages[-1], 'check')
        self.assertLessEqual(stages.index('check'), 5)

    def test_the_same_draft_is_not_another_round(self):
        self.begin()
        draft = GOOD.replace('## Q2 Weather\n', '## Weather\n')
        self.assertEqual([self.status(draft)['round'] for _ in range(4)], [1] * 4)

    def test_depth_and_confirmation(self):
        five = '\n'.join(f'- Q{n}: Question number {n}?' for n in range(1, 6))
        self.begin(five)
        state = self.status()
        self.assertEqual((state['depth'], state['stage']), ('deep', 'frame'))
        self.assertIn('Q5 Question number 5?', state['ask_user'][-1]['question'])
        self.assertEqual(self.status(confirmed=True)['stage'], 'answer')
        Path(state['paths']['plan']).write_text(five.replace('number 5', 'number 55'))
        self.assertEqual(self.status()['stage'], 'frame')  # the yes was for other questions
        self.assertEqual(self.status(confirmed=False)['stage'], 'answer')
        self.status(GOOD)
        self.assertIn('Question not confirmed by the person who asked.', ops.report(self.project, net=self.web).data['header_lines'])

    def test_a_project_can_always_confirm(self):
        self.begin()
        (self.project / '.research-loom/config.json').write_text('{"confirm": "always"}')
        self.assertEqual(self.status()['stage'], 'frame')

    def test_one_source_is_named_unless_it_is_the_original_record(self):
        self.begin('- Q1: How many sites failed?')
        one = '## Answer\nMost of the sites failed their first inspection.[^1]\n\n[^1]: "nine of twelve sites failed the first inspection" https://a.example/x\n'
        self.assertEqual([i['kind'] for i in self.status(one)['loose_ends']], ['single_source'])
        view = ops.report(self.project, net=self.web).data
        self.assertTrue(view['claims'][0]['marks'][0].startswith('Single source'))
        Path(self.status()['paths']['plan']).write_text('- Q1: How many sites failed?\n\n## Primary records\n- https://a.example/x')
        self.assertEqual(self.status()['loose_ends'], [])

    def test_two_pages_of_one_site_are_one_source_and_two_papers_are_two(self):
        def kinds(a, b):
            claim = cite.parse(f'## Answer\nMost sites failed on both of these pages.[^1][^2]\n\n[^1]: "nine of twelve sites failed" {a}\n[^2]: "nine of the twelve failed" {b}')[1][0]
            return [i['kind'] for i in audit.facts([('c', claim, 'located')], [], [])]
        self.assertEqual(kinds('https://a.example/x', 'https://www.a.example/y'), ['single_source'])
        self.assertEqual(kinds('https://a.example/x', 'https://b.example/y'), [])
        self.assertEqual(kinds('https://arxiv.org/abs/2401.00001', 'https://arxiv.org/abs/2402.00002'), [])

    def test_headings_that_only_look_like_ours(self):
        def read(text):
            return [(c.sub_question, c.key) for c in cite.parse(text + '\nRevenue grew a lot in that whole period.')[1]]
        self.assertEqual(read('## Q1 How did revenue change?\n### Growth in Q3 2024'), [('Q1', False)])
        self.assertEqual(read("## Q3 2024 results"), [('', False)])
        self.assertEqual(read('# Answer engines and their citations\n## Background'), [('', False)])
        for name in ('Answer', 'The short answer', 'Short answer: yes', '**Answer**', '1. Answer', 'Answer (brief)', 'Answer to the question'):
            self.assertEqual(read('## ' + name), [('', True)], name)

    def test_nothing_can_be_confirmed_before_there_is_a_plan(self):
        self.begin('')
        self.assertRaises(LoomError, self.status, confirmed=True)

    def test_a_changed_failure_is_shown(self):
        self.begin()
        url = 'https://gone.example/z'
        text = GOOD.replace('## Q2 Weather\n', 'Some of the other sites closed soon after that (https://gone.example/z).\n\n## Q2 Weather\n')
        for reason, detail in (('fetch_failed', 'timed out'), ('blocked', 'HTTP 403')):
            self.web = Web(**{url: Response(url, url, 403, reason=reason, detail=detail)})
            self.status(text)
            text += '\n'
        sources = ops.report(self.project, net=self.web).data['sources'].values()
        self.assertEqual([s['detail'] for s in sources if s['address'] == url], ['HTTP 403'])

    def test_a_draft_without_the_answer_heading_is_told(self):
        self.begin()
        self.assertIn('missing_heading', [i['kind'] for i in self.status(GOOD.replace('## Answer', '## Overview'))['loose_ends']])

    def test_sessions_keep_their_own_run_and_a_new_one_can_resume(self):
        first = self.begin()
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 'two'}):
            second = ops.start('Another question entirely?', self.project)
        self.assertEqual(self.status()['run_id'], first['run_id'])
        self.assertEqual(ops.start('How many sites failed?', self.project)['run_id'], first['run_id'])
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 'three'}):
            self.assertEqual(self.status()['run_id'], first['run_id'])  # the one used last
        self.assertNotEqual(first['run_id'], second['run_id'])

    def test_plan_problems_name_the_line(self):
        self.assertEqual(plan.read('- Q1: One?\n- Q1: Two?')['problems'], ['line 2: Q1 is used twice'])
        self.assertTrue(plan.read('Some thoughts')['problems'])
        for line in ('- Q2: What?', '2. **Q2** — What?', '### Q2. What?', '**Q2:** What?'):
            self.assertEqual(plan.read(line)['sub_questions'], [{'id': 'Q2', 'text': 'What?'}], line)

    def test_nothing_to_do_without_a_run(self):
        for call in (lambda: ops.status(self.project), lambda: ops.report(self.project), lambda: ops.start('  ', self.project), lambda: ops.guide('nope')):
            self.assertRaises(LoomError, call)
        self.begin()
        self.assertRaises(LoomError, ops.report, self.project)


class ConsentTests(RunCase):
    def test_nothing_is_recorded_until_yes_and_it_is_asked_once(self):
        self.assertIn('record what', self.begin()['ask_user'][0]['question'])
        self.assertIsNone(find_ledger(self.project))
        ops.consent(self.project, capture=True)
        self.assertIsNotNone(find_ledger(self.project))
        self.assertEqual(self.status()['ask_user'], [])
        ops.consent(self.project, capture=False)
        self.assertIsNone(find_ledger(self.project))
        self.assertEqual((self.status()['ask_user'], self.status()['capture']), ([], 'off'))


    def test_yes_by_loom_init_replaces_an_earlier_no(self):
        from loom_capture.cli import main as loom
        ops.consent(self.project, capture=False)
        with contextlib.redirect_stdout(io.StringIO()):
            loom(['init', '--project', str(self.project)])
        self.assertIsNotNone(find_ledger(self.project))

    def test_the_page_only_claims_what_was_recorded(self):
        def said():
            return [x for x in ops.report(self.project, net=self.web).data['header_lines'] if 'record' in x.lower()]
        self.begin()
        self.status(GOOD)
        self.assertEqual(said(), ['No record of what the agent was shown.'])
        ops.consent(self.project, capture=True)
        self.hook()
        self.assertEqual(said(), ['Recording was on, but nothing was recorded during this run.'])
        Ledger(self.project).add(harness='x', tool='y', kind='fetch', session_id='someone else')
        self.assertIn('nothing was recorded', said()[0])
        Ledger(self.project).add(harness='x', tool='y', kind='fetch', session_id='one')
        self.assertIn('only from partway', said()[0])


class HookTests(RunCase):
    def test_the_agent_is_told_the_command(self):
        said = self.hook('SessionStart')['hookSpecificOutput']['additionalContext']
        path = said.split('"')[1]
        done = subprocess.run([sys.executable, path, '--version'], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_stop_writes_the_page_once(self):
        state = self.begin()
        self.status(GOOD)
        self.assertIn(Path(state['paths']['page']).as_uri(), self.hook()['systemMessage'])
        self.assertNotIn('Checked against stored text only.', Path(state['paths']['page']).read_text())  # status had checked it online
        self.assertIsNone(self.hook())
        self.assertEqual(self.status()['round'], 1)

    def test_a_check_when_a_turn_ends_is_not_a_round_and_is_done_again_online(self):
        state = self.begin()
        Path(state['paths']['draft']).write_text(GOOD)
        self.hook()
        page = Path(state['paths']['page']).read_text()
        self.assertIn('Checked against stored text only.', page)
        self.assertIn('Partial: it ended before', page)
        state = self.status()
        self.assertEqual((state['stage'], state['round'], state['counts']['rows']['located']), ('review', 1, 4))

    def test_ending_a_turn_to_ask_does_not_answer_for_the_user(self):
        state = self.begin('\n'.join(f'- Q{n}: Question number {n}?' for n in range(1, 6)))
        self.assertEqual(self.status(GOOD)['stage'], 'frame')
        self.hook()
        self.assertEqual(self.status()['stage'], 'frame')
        self.assertIn('sub-questions were not confirmed', Path(state['paths']['page']).read_text())

    def test_later_chat_does_not_replace_the_page(self):
        state = self.begin()
        self.hook(last_assistant_message=GOOD)
        before = Path(state['paths']['page']).read_text()
        self.assertIsNone(self.hook(last_assistant_message=GOOD.replace('Sites', 'Recipes')))
        self.assertEqual(Path(state['paths']['page']).read_text(), before)

    def test_stop_is_silent_when_there_is_nothing_to_finish(self):
        self.assertIsNone(self.hook())
        self.assertFalse((self.project / '.research-loom').exists())
        self.begin()
        self.assertIsNone(self.hook(last_assistant_message='Which country do you mean?'))
        self.status(GOOD)
        self.assertIsNone(self.hook(session='two'))
        self.assertIsNone(self.hook(background_tasks=[{'id': 'x'}]))
        ops.report(self.project, net=self.web)
        self.assertIsNone(self.hook())

    def test_a_report_given_only_in_the_chat_still_gets_a_page(self):
        state = self.begin()
        self.assertIn('Page:', self.hook(last_assistant_message=GOOD)['systemMessage'])
        self.assertTrue(Path(state['paths']['page']).exists())

    def test_the_run_says_whether_hooks_were_seen(self):
        self.begin()
        ops.consent(self.project, capture=True)
        self.assertEqual(self.status()['capture'], 'no_hooks_seen')
        self.hook()
        self.assertEqual(self.status()['capture'], 'on')


class EndingTests(RunCase):
    """The agent stops too early: it is asked a limited number of times, then the page says so."""

    def turn(self, turn='t1', session='one'):
        self.hook('UserPromptSubmit', session=session, prompt_id=turn)

    def stop(self, said='Done.', turn='t1', **extra):
        return self.hook(prompt_id=turn, last_assistant_message=said, **extra) or {}

    def open(self, **extra):
        (self.project / '.research-loom').mkdir(exist_ok=True)
        self.turn()
        return self.begin(**extra)

    def test_an_unfinished_run_is_asked_about_once_and_then_marked(self):
        state = self.open()
        asked = self.stop()
        self.assertEqual(asked['decision'], 'block')
        self.assertIn('Next stage: answer', asked['reason'])
        self.assertIn('Page:', self.stop()['systemMessage'])
        page = Path(state['paths']['page']).read_text()
        self.assertIn('the agent stopped before writing a report', page)
        self.assertIn('was asked 1 time to finish', page)
        self.assertEqual(self.stop(), {})

    def test_gaps_are_asked_about_and_the_page_names_them(self):
        state = self.open()
        self.status(GOOD.replace('## Q2 Weather\nThe spring was unusually wet in the north.[^2]\n\n', ''))
        self.assertIn('Next stage: research', self.stop()['reason'])
        self.assertIn('Page:', self.stop()['systemMessage'])
        self.assertIn('some sub-questions have no answer', Path(state['paths']['page']).read_text())

    def test_text_is_asked_about_twice_and_never_again(self):
        state = self.open()
        bad = GOOD.replace('nine of twelve sites failed the first', 'ten of twelve sites failed the first')
        self.status(bad)
        self.assertIn('Next stage: write', self.stop()['reason'])
        Path(state['paths']['draft']).write_text(bad + '\n')
        self.assertIn('changed after its last check', self.stop()['reason'])
        self.assertIn('Page:', self.stop()['systemMessage'])
        self.assertIn('was asked 2 times', Path(state['paths']['page']).read_text())
        self.turn('t2')
        self.assertEqual(self.stop(turn='t2'), {})

    def test_never_while_a_person_is_asked_or_work_goes_on(self):
        self.open()
        self.assertEqual(self.stop('May I record what the tools return?'), {})
        self.assertEqual(self.stop('記録してもよいですか？'), {})
        self.assertEqual(self.stop(background_tasks=[{'id': 'x'}]), {})
        self.assertEqual(self.stop()['decision'], 'block')

    def test_question_marks_in_addresses_and_headings_are_not_questions(self):
        self.open()
        self.assertEqual(self.stop('# Did many sites fail?\n\nYes. Source: [study](https://a.example/?p=15611)')['decision'], 'block')

    def test_never_about_a_question_waiting_for_a_yes(self):
        self.open(plan_text='\n'.join(f'- Q{n}: Question number {n}?' for n in range(1, 6)))
        self.assertEqual(self.status()['stage'], 'frame')
        self.assertEqual(self.stop('Please confirm the sub-questions above.'), {})

    def test_never_about_an_older_turn_or_without_a_record_of_the_turn(self):
        self.begin()
        self.assertEqual(self.stop(), {})  # UserPromptSubmit has not run
        self.turn('t2')
        self.assertEqual(self.stop('It is Tuesday.', turn='t2'), {})

    def test_a_person_editing_between_turns_is_not_the_agent(self):
        state = self.open()
        self.status(GOOD)
        ops.report(self.project, net=self.web)
        self.assertEqual(self.stop(), {})
        Path(state['paths']['draft']).write_text(GOOD.replace('unusually wet', 'very wet'))
        self.turn('t2')
        self.assertNotIn('decision', self.stop('It is Tuesday.', turn='t2'))

    def test_an_edit_after_the_page_is_checked_again(self):
        state = self.open()
        self.status(GOOD)
        ops.report(self.project, net=self.web)
        self.turn('t2')
        Path(state['paths']['draft']).write_text(GOOD.replace('unusually wet', 'very wet'))
        self.assertIn('changed after its last check', self.stop(turn='t2')['reason'])

    def test_a_finished_run_carries_no_complaint(self):
        self.open()
        self.stop()
        self.status(GOOD)
        view = ops.report(self.project, net=self.web).data
        self.assertFalse([x for x in view['header_lines'] if 'was asked' in x])

    def test_it_can_be_switched_off(self):
        self.open()
        (self.project / '.research-loom/config.json').write_text('{"ask_to_finish": "never"}')
        self.assertEqual(self.stop(), {})


class GuideTests(RunCase):
    def test_every_stage_has_text_and_the_evidence_rule_is_filled_in(self):
        for stage in STAGES:
            self.assertGreater(len(guide(stage)), 100, stage)
        self.assertIn(cite.FORMAT, guide('answer'))
        self.assertFalse([s for s in STAGES if '{{' in guide(s)])

    def test_a_swapped_skill_is_served_and_a_missing_one_is_not_replaced(self):
        folder = self.project / '.research-loom'
        folder.mkdir()
        (folder / 'config.json').write_text('{"stages": {"synthesize": "my-own-writer"}}')
        self.assertIn('my-own-writer', guide('write', self.project))
        self.assertNotIn('research-loom-synthesize', guide('write', self.project))
        with mock.patch.dict(os.environ, {'RLOOM_STAGE_SYNTHESIZE': 'from-environment'}):
            self.assertIn('from-environment', guide('write', self.project))

    def test_a_goal_brings_its_own_skills(self):
        folder = self.project / '.research-loom'
        folder.mkdir()
        (folder / 'config.json').write_text(json.dumps({'stages': {'search-plan': 'for-all'}, 'goals': [
            {'id': 'g1', 'stages': {'search-plan': 'for-g1'}, 'search_branches': [{'id': 'a', 'skill': 'search-g1', 'source': 'x'}]}]}))
        self.assertIn('for-all', ops.guide('plan', self.project))
        ops.start('How many?', self.project, goal='g1')
        self.assertIn('for-g1', ops.guide('plan', self.project))
        self.assertIn('search-g1', ops.guide('answer', self.project))
        self.assertRaises(LoomError, ops.start, 'Why?', self.project, goal='g2')

    def test_the_example_in_the_guide_is_read_the_way_it_says(self):
        example = guide('answer').split('```markdown\n')[1].split('```')[0]
        claims = cite.parse(example)[1]
        self.assertEqual([(c.key, c.sub_question) for c in claims if c.evidence], [(True, ''), (False, 'Q1')])
        example = guide('plan').split('```markdown\n')[1].split('```')[0]
        read = plan.read(example)
        self.assertEqual([len(read[k]) for k in ('sub_questions', 'assumptions', 'primary', 'problems')], [2, 1, 1, 0])


class SharedTests(RunCase):
    def test_values_survive_many_writers(self):
        path = self.project / 'v.json'

        def add(n):
            with kv.locked(path) as values:
                values[str(n)] = n
        threads = [threading.Thread(target=add, args=(n,)) for n in range(40)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(len(kv.read(path)), 40)

    def test_two_processes_share_one_queue_per_site(self):
        at, clock = [], self.project / 'hosts.json'

        def once(url, *_):
            import time
            at.append(time.monotonic())
            return 200, None, 'text/plain', b'words', False, None, 'pinned'
        nets = [Net(interval=.2, robots=False, once=once, shared=clock) for _ in range(3)]
        threads = [threading.Thread(target=n.get, args=('https://a.example/x',)) for n in nets]
        [t.start() for t in threads]
        [t.join() for t in threads]
        at.sort()
        self.assertTrue(all(b - a > .15 for a, b in zip(at, at[1:])), at)

    def test_the_command_line_runs_a_whole_brief(self):
        def call(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), mock.patch('research_loom.sources.net.Net', lambda **_: self.web):
                self.assertEqual(cli.main([*args, '--project', str(self.project)]), 0)
            return out.getvalue()
        said = call('start', 'How many sites failed?')
        self.assertIn('ASK THE USER', said)
        folder = self.project / 'research/how-many-sites-failed'
        (folder / 'plan.md').write_text(PLAN)
        (folder / 'report.md').write_text(GOOD)
        self.assertIn('Next stage: review', call('status'))
        self.assertIn('submit-review - --project', call('review-tasks'))
        self.assertIn((folder / 'report.html').as_uri(), call('report'))
        call('consent', '--capture', 'yes')
        self.assertIn('Deleted', call('purge'))
        self.assertTrue((folder / 'report.md').exists())


if __name__ == '__main__':
    unittest.main()
