import json
import os
import shlex
import stat
import struct
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent

# The real class, captured before any test can patch `agent.RPC`. A test that needs the
# genuine class must use this rather than reading the module attribute at call time:
# the attribute is patched by many tests here, and a leaked patch turns
# `agent.RPC.__new__(agent.RPC)` into `Mock.__new__(<Mock instance>)`, which raises
# `TypeError: issubclass() arg 1 must be a class` instead of failing as a test.
# Observed in CI on 2026-09-16 while green locally. The leak was diagnosed the same
# day: FinalReviewTests.tearDown restarted the patcher its own daemon() had not
# stopped, which only leaks on a Python without the double-start guard — CI's 3.12.3.
# Fixed there and held by FixtureIsolationTests below.
REAL_RPC = agent.RPC

# Staleness fields every `partners` row carries: an invalid row judges nothing,
# a freshly paired valid row with no requests is not stale.
INVALID_ACTIVITY = {'last_request_at': None, 'last_reply_at': None, 'stale': None, 'stale_reason': None}
FRESH_ACTIVITY = {'last_request_at': None, 'last_reply_at': None, 'stale': False, 'stale_reason': None}


class HelpTests(unittest.TestCase):
    def test_all_help_routes_work_without_project_or_provider_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            for command in ([], ['sessions'], ['pair'], ['start'], ['ask'], ['status'], ['wait'],
                            ['identity'], ['handoff'], ['adopt'], ['arrival'], ['partners'],
                            ['retire']):
                with self.subTest(command=command):
                    result = subprocess.run(
                        [sys.executable, '-B', agent.__file__, *command, '--help'],
                        cwd=directory, env={**os.environ, 'PATH': ''},
                        capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, '')
                    self.assertIn('usage:', result.stdout)
                    self.assertEqual(list(Path(directory).iterdir()), [])


class GeminiWorkerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, timeout=10)
        self.prompt = self.root / 'prompt.md'
        self.prompt.write_text('- Review this implementation.')
        self.start = [sys.executable, '-B', agent.__file__, '--project', str(self.root),
                      'start', '--provider', 'gemini', '--alias', 'review',
                      '--prompt-file', str(self.prompt), '--role', 'Reviewer']

    def test_start_wait_and_reopen_gemini_worker(self):
        fixture = Path(agent.__file__).resolve().parents[2] / 'conductor/scripts/tests/fake_cli.py'
        agy = self.root / 'agy'
        agy.write_text('#!/bin/sh\nexec ' + shlex.join([sys.executable, str(fixture), 'gemini']) + ' "$@"\n')
        agy.chmod(0o700)
        env = {**os.environ, 'PATH': str(self.root) + os.pathsep + os.environ['PATH']}
        start = subprocess.run(self.start + ['--kind', 'worker', '--model', 'gemini-helium', '--effort', 'high'],
                               env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(start.returncode, 0, start.stderr)
        worker = json.loads(start.stdout)
        self.assertEqual(worker['kind'], 'worker')
        runner = [sys.executable, '-B', worker['runner'], '--project', str(self.root)]
        wait = subprocess.run(runner + ['wait', worker['request_id'], '--timeout', '10'],
                              env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(wait.returncode, 0, wait.stdout + wait.stderr)
        first = json.loads(wait.stdout)
        self.assertEqual(first['status'], 'completed')
        self.assertEqual(first['model'], 'gemini-helium-high')
        self.assertIn(self.prompt.read_text(), first['reply'])
        resume = subprocess.run(runner + ['run', '--target', 'gemini', '--session', first['session'],
                                         '--role', 'Builder', '--write', '--timeout', '10'],
                                input='Apply the follow-up.', env=env,
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(resume.returncode, 0, resume.stdout + resume.stderr)
        reopened = json.loads(resume.stdout)
        self.assertEqual(reopened['status'], 'completed')
        self.assertEqual(reopened['session_id'], first['session_id'])
        self.assertEqual(reopened['authority'], 'project edits')

    def test_start_refuses_gemini_partner(self):
        result = subprocess.run(self.start + ['--kind', 'partner'],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Gemini is supported only for workers', result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertFalse((agent.Agent(self.root).state / 'partners').exists())

    def test_invalid_gemini_launch_leaves_worker_alias_available(self):
        app = agent.Agent(self.root)
        for model, effort, message in (
            ('gemini-helium-high', 'low', 'effort suffix disagrees'),
            ('gemini-4-carbon', 'xhigh', 'does not support xhigh'),
            (None, 'max', 'Gemini effort must be'),
        ):
            with self.subTest(model=model, effort=effort):
                with patch.object(agent, 'command') as run:
                    with self.assertRaisesRegex(ValueError, message):
                        app.start('gemini', 'worker', 'review', self.prompt, 'Reviewer',
                                  model=model, effort=effort)
                run.assert_not_called()
                self.assertFalse((app.state / 'workers/review.json').exists())
        with patch.object(agent, 'command', return_value='{"status":"starting"}') as run:
            app.start('gemini', 'worker', 'review', self.prompt, 'Reviewer', effort='medium')
        args = run.call_args.args[0]
        self.assertEqual(args[args.index('--effort') + 1], 'medium')
        self.assertNotIn('--model', args)

    def test_gemini_identity_pair_and_adopt_are_refused_before_lookup(self):
        app = agent.Agent(self.root)
        sid = str(uuid.uuid4())
        with patch.object(agent, 'live_target') as lookup:
            for call, args in ((app.identity, ()), (app.pair, (sid, 'review')),
                               (app.adopt, ('review', sid))):
                with self.subTest(method=call.__name__):
                    with self.assertRaisesRegex(ValueError, 'Gemini is supported only for workers'):
                        call('gemini', *args)
        lookup.assert_not_called()
        self.assertFalse((app.state / 'partners').exists())


class SuccessionTests(unittest.TestCase):
    def setUp(self):
        host = patch.object(agent, 'machine_identity', return_value='fixture-machine')
        host.start()
        self.addCleanup(host.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        subprocess.run(['git', 'init', '-q', self.temp.name], check=True)
        self.app = agent.Agent(self.temp.name)
        self.old, self.new = str(uuid.uuid4()), str(uuid.uuid4())
        with patch.object(agent, 'live_target'):
            self.app.pair('claude', self.old, 'partner', 'Reviewer')
        self.path = self.app.state / 'partners/partner.json'
        self.record = self.app.root / 'handoff.md'
        self.record.write_text('The reviewer role continues from this saved place.\n')

    def identity(self, sid):
        return patch.object(self.app, 'identity', return_value={'id': sid, 'provider': 'claude'})

    def prepare(self):
        with self.identity(self.old):
            return self.app.handoff('claude', 'partner', 'handoff.md')

    def test_identity_selects_provider_env_and_requires_native_corroboration_without_writes(self):
        before = self.path.read_bytes()
        for provider, key in [('claude', 'CLAUDE_CODE_SESSION_ID'), ('codex', 'CODEX_THREAD_ID')]:
            with patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': self.old,
                                        'CODEX_THREAD_ID': self.new}, clear=True):
                sid = os.environ[key]
                with patch.object(agent, 'live_target', return_value={'id': sid}) as native:
                    result = self.app.identity(provider)
                native.assert_called_once_with(self.app.root, provider, sid)
                self.assertEqual(result['identity_source'], key)
                self.assertTrue(result['self'])
                with patch.object(agent, 'live_target', side_effect=agent.Unavailable('Not in project')):
                    with self.assertRaises(agent.Unavailable):
                        self.app.identity(provider)
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(agent.Unavailable):
                    self.app.identity(provider)
        self.assertEqual(self.path.read_bytes(), before)

    def test_same_id_is_byte_preserving_even_with_prepared_handoff(self):
        self.prepare()
        before = self.path.read_bytes()
        with self.identity(self.old):
            result = self.app.adopt('claude', 'partner', self.old)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(result['handoff'], json.loads(before)['handoff'])

    def test_handoff_consumed_role_kept_and_request_bytes_untouched(self):
        self.prepare()
        request = self.app.folder('requests') / (str(uuid.uuid4()) + '.json')
        original = {'session': self.old, 'project': str(self.app.root),
                    'status': 'reply-received', 'reply': 'Original review'}
        agent.atomic_json(request, original)
        before = request.read_bytes()
        with self.identity(self.new), patch.object(self.app, 'ask', side_effect=AssertionError('No dispatch')):
            result = self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        self.assertEqual(result['id'], self.new)
        self.assertEqual(result['partner_role'], 'Reviewer')
        self.assertEqual(result['previous']['id'], self.old)
        self.assertNotIn('handoff', result)
        self.assertNotIn('owned', result)
        self.assertEqual(request.read_bytes(), before)
        self.assertEqual(self.app.status(request.stem), original)
        self.assertEqual(json.loads(self.path.read_text()), result)
        self.assertEqual(subprocess.check_output(['git', 'status', '--porcelain'],
                                                cwd=self.app.root, text=True), '?? handoff.md\n')

    def test_missing_authority_and_stale_expected_id_do_not_write(self):
        before = self.path.read_bytes()
        with self.identity(self.new):
            for old in (self.old, str(uuid.uuid4())):
                with self.assertRaises(ValueError):
                    self.app.adopt('claude', 'partner', old)
                self.assertEqual(self.path.read_bytes(), before)
            result = self.app.adopt('claude', 'partner', self.old, confirm=True)
        self.assertEqual(result['id'], self.new)

    def recover_listing(self, current, others=()):
        rows = [{'sessionId': sid, 'cwd': str(self.app.root)}
                for sid in (current, *others)]
        return patch.object(agent, 'command', return_value=json.dumps(rows))

    def test_two_restarts_keep_role_and_refresh_recovery_without_dispatch(self):
        self.prepare()
        with self.identity(self.new):
            first = self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        self.assertEqual(first['recovery']['from_session'], self.new)
        third = str(uuid.uuid4())
        with self.identity(third), self.recover_listing(third), \
                patch.object(self.app, 'ask', side_effect=AssertionError('No dispatch')):
            result = self.app.adopt('claude', 'partner', self.new, 'handoff.md')
        self.assertEqual(result['id'], third)
        self.assertEqual(result['partner_role'], 'Reviewer')
        self.assertEqual(result['previous']['id'], self.new)
        self.assertEqual(result['recovery']['from_session'], third)
        self.assertNotIn('handoff', result)

    def test_recovery_refuses_present_predecessor_or_unavailable_listing(self):
        self.prepare()
        with self.identity(self.new):
            self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        before = self.path.read_bytes()
        third = str(uuid.uuid4())
        probes = [self.recover_listing(third, (self.new,)),
                  patch.object(agent, 'command', side_effect=agent.Unavailable('Offline')),
                  patch.object(agent, 'command', return_value='{}'),
                  patch.object(agent, 'command', return_value='[{}]'),
                  patch.object(agent, 'command', return_value=json.dumps([
                      {'sessionId': third, 'cwd': '/tmp'},
                      {'sessionId': self.new, 'cwd': '/outside-this-project'}])),
                  patch.object(agent, 'command', return_value=json.dumps([
                      {'sessionId': third, 'cwd': '/tmp'}])),
                  self.recover_listing(str(uuid.uuid4()))]
        for probe in probes:
            with self.identity(third), probe:
                with self.assertRaises((ValueError, agent.Unavailable)):
                    self.app.adopt('claude', 'partner', self.new, 'handoff.md')
            self.assertEqual(self.path.read_bytes(), before)

    def test_restart_refuses_other_machine_missing_host_and_retired_identity(self):
        self.prepare()
        with self.identity(self.new):
            self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        original = json.loads(self.path.read_text())
        third = str(uuid.uuid4())
        for host in ('different-machine', None):
            changed = json.loads(json.dumps(original))
            changed['recovery']['host'] = host
            agent.atomic_json(self.path, changed)
            before = self.path.read_bytes()
            with self.identity(third), self.recover_listing(third):
                with self.assertRaisesRegex(agent.Unavailable, 'same recorded machine'):
                    self.app.adopt('claude', 'partner', self.new, 'handoff.md')
            self.assertEqual(self.path.read_bytes(), before)
        agent.atomic_json(self.path, original)
        with self.identity(third), self.recover_listing(third):
            self.app.adopt('claude', 'partner', self.new, 'handoff.md')
        fourth = str(uuid.uuid4())
        with self.identity(fourth), self.recover_listing(fourth):
            self.app.adopt('claude', 'partner', third, 'handoff.md')
        before = self.path.read_bytes()
        for retired in (self.old, self.new, third):
            with self.identity(retired), self.recover_listing(retired):
                with self.assertRaisesRegex(agent.Unavailable, 'relinquished'):
                    self.app.adopt('claude', 'partner', fourth, 'handoff.md')
            self.assertEqual(self.path.read_bytes(), before)

    def test_recovery_refuses_changed_pointer_and_cancel_revokes_it(self):
        self.prepare()
        with self.identity(self.new):
            self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        before = self.path.read_bytes()
        self.record.write_text('A different saved account.\n')
        third = str(uuid.uuid4())
        with self.identity(third), self.recover_listing(third):
            with self.assertRaises(ValueError):
                self.app.adopt('claude', 'partner', self.new, 'handoff.md')
        self.assertEqual(self.path.read_bytes(), before)
        with self.identity(self.new):
            result = self.app.handoff('claude', 'partner', cancel=True)
        self.assertNotIn('recovery', result)
        with self.identity(third), self.recover_listing(third):
            with self.assertRaises(ValueError):
                self.app.adopt('claude', 'partner', self.new, 'handoff.md')

    def test_recovery_never_infers_codex_absence_from_saved_threads(self):
        self.prepare()
        with self.identity(self.new):
            self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        record = json.loads(self.path.read_text())
        record['provider'] = 'codex'
        agent.atomic_json(self.path, record)
        before = self.path.read_bytes()
        with self.identity(str(uuid.uuid4())), \
                patch.object(agent, 'command', side_effect=AssertionError('No discovery')):
            with self.assertRaises(agent.Unavailable):
                self.app.adopt('codex', 'partner', self.new, 'handoff.md')
        self.assertEqual(self.path.read_bytes(), before)

    def test_new_handoff_supersedes_recovery_and_explicit_replacement_drops_it(self):
        self.prepare()
        with self.identity(self.new):
            self.app.adopt('claude', 'partner', self.old, 'handoff.md')
            self.record.write_text('New closeout.\n')
            result = self.app.handoff('claude', 'partner', 'handoff.md')
        self.assertNotIn('recovery', result)
        self.assertEqual(result['handoff']['sha256'], agent.hashlib.sha256(self.record.read_bytes()).hexdigest())
        with self.identity(str(uuid.uuid4())):
            result = self.app.adopt('claude', 'partner', self.new, confirm=True)
        self.assertNotIn('recovery', result)
        self.assertNotIn('handoff', result)

    def test_planned_handoff_survives_unavailable_fingerprint_but_recovery_refuses(self):
        failures = [agent.Unavailable('Host unknown'), FileNotFoundError('No machine-id'),
                    ValueError('Bad host metadata'), subprocess.TimeoutExpired('ioreg', 5)]
        original = self.path.read_bytes()
        for failure in failures:
            self.path.write_bytes(original)
            with patch.object(agent, 'machine_identity', side_effect=failure):
                self.prepare()
                with self.identity(self.new):
                    result = self.app.adopt('claude', 'partner', self.old, 'handoff.md')
            self.assertEqual(result['id'], self.new)
            self.assertEqual(result['partner_role'], 'Reviewer')
            self.assertIsNone(result['recovery']['host'])
            before = self.path.read_bytes()
            third = str(uuid.uuid4())
            with self.identity(third), self.recover_listing(third):
                with self.assertRaisesRegex(agent.Unavailable, 'same recorded machine'):
                    self.app.adopt('claude', 'partner', self.new, 'handoff.md')
            self.assertEqual(self.path.read_bytes(), before)

    def test_competing_recoveries_have_one_winner(self):
        self.prepare()
        with self.identity(self.new):
            self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        barrier = threading.Barrier(2)
        results = []
        ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        apps = {sid: agent.Agent(self.temp.name) for sid in ids}
        def run(sid):
            app = apps[sid]
            def identity(provider):
                barrier.wait(timeout=5)
                return {'id': sid}
            app.identity = identity
            try:
                results.append(('ok', app.adopt('claude', 'partner', self.new, 'handoff.md')['id']))
            except ValueError:
                results.append(('refused', sid))
        with self.recover_listing(ids[0], (ids[1],)):
            threads = [threading.Thread(target=run, args=(sid,)) for sid in ids]
            for thread in threads: thread.start()
            for thread in threads: thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sorted(row[0] for row in results), ['ok', 'refused'])

    def test_changed_handoff_and_wrong_handoff_refused(self):
        self.prepare()
        before = self.path.read_bytes()
        other = self.app.root / 'other.md'
        other.write_bytes(self.record.read_bytes())
        with self.identity(self.new):
            with self.assertRaises(ValueError):
                self.app.adopt('claude', 'partner', self.old, 'other.md')
            self.record.write_text('Changed scope.\n')
            with self.assertRaises(ValueError):
                self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        self.assertEqual(self.path.read_bytes(), before)

    def test_out_only_designates_its_own_binding_and_can_cancel(self):
        before = self.path.read_bytes()
        with self.identity(self.new):
            with self.assertRaises(ValueError):
                self.app.handoff('claude', 'partner', 'handoff.md')
        self.assertEqual(self.path.read_bytes(), before)
        self.prepare()
        with self.identity(self.old):
            result = self.app.handoff('claude', 'partner', cancel=True)
        self.assertNotIn('handoff', result)
        with self.identity(self.new):
            with self.assertRaises(ValueError):
                self.app.adopt('claude', 'partner', self.old, 'handoff.md')

    def test_out_preflight_explicit_replacement_then_final_record_designation(self):
        # A contact alias does not confer the established role. The caller's
        # explicit selection is represented by confirm=True, not inferred here.
        with patch.object(agent, 'live_target'):
            self.app.pair('claude', self.new, 'contact')
        contact = self.app.state / 'partners/contact.json'
        contact_before = contact.read_bytes()
        before = self.path.read_bytes()
        with self.identity(self.new):
            with self.assertRaises(ValueError):
                self.app.handoff('claude', 'partner', 'handoff.md')
            self.assertEqual(self.path.read_bytes(), before)
            current = self.app.adopt('claude', 'partner', self.old, confirm=True)
            self.assertEqual(current['id'], self.new)
            self.assertEqual(current['partner_role'], 'Reviewer')
            self.assertNotIn('handoff', current)
            self.assertNotIn('recovery', current)
            self.record.write_text('Final saved account, after preflight.\n')
            designated = self.app.handoff('claude', 'partner', 'handoff.md')
        self.assertEqual(designated['handoff']['from_session'], self.new)
        self.assertEqual(designated['handoff']['sha256'],
                         agent.hashlib.sha256(self.record.read_bytes()).hexdigest())
        successor = str(uuid.uuid4())
        with self.identity(successor):
            restored = self.app.adopt('claude', 'partner', self.new, 'handoff.md')
        self.assertEqual(restored['partner_role'], 'Reviewer')
        self.assertEqual(restored['id'], successor)
        self.assertEqual(contact.read_bytes(), contact_before)

    def test_review_cadence_survives_handoff_second_restart_and_explicit_replacement(self):
        with patch.object(agent, 'live_target'):
            self.app.pair('claude', self.old, 'partner', review_cadence=['before-push', 'end'])
        self.prepare()
        with self.identity(self.new), patch.object(self.app, 'ask', side_effect=AssertionError('No dispatch')):
            first = self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        # Fails if adopt's review_cadence copy line is removed.
        self.assertEqual(first.get('review_cadence'), ['before-push', 'end'])
        self.assertEqual(json.loads(self.path.read_text()).get('review_cadence'), ['before-push', 'end'])
        third = str(uuid.uuid4())
        with self.identity(third), self.recover_listing(third):
            second = self.app.adopt('claude', 'partner', self.new, 'handoff.md')
        self.assertEqual((second['id'], second.get('review_cadence'), second['partner_role']),
                         (third, ['before-push', 'end'], 'Reviewer'))
        fourth = str(uuid.uuid4())
        with self.identity(fourth):
            replaced = self.app.adopt('claude', 'partner', third, confirm=True)
        self.assertEqual((replaced['id'], replaced.get('review_cadence'), replaced['partner_role']),
                         (fourth, ['before-push', 'end'], 'Reviewer'))
        row = self.app.partners()['partners'][0]
        self.assertEqual((row['review_cadence'], row['valid']), (['before-push', 'end'], True))

    def test_malformed_stored_cadence_is_carried_unchanged_and_reported_by_readers(self):
        stored = json.loads(self.path.read_text())
        stored['review_cadence'] = ['on-request', 'end']
        agent.atomic_json(self.path, stored)
        with self.identity(self.new):
            successor = self.app.adopt('claude', 'partner', self.old, confirm=True)
        self.assertEqual(successor['id'], self.new)
        self.assertEqual(successor.get('review_cadence'), ['on-request', 'end'])
        self.assertEqual(json.loads(self.path.read_text()).get('review_cadence'), ['on-request', 'end'])
        with self.assertRaisesRegex(ValueError, 'Invalid review cadence'):
            self.app.notice_binding(self.path)
        row = self.app.partners()['partners'][0]
        self.assertFalse(row['valid'])
        self.assertIsNone(row['review_cadence'])
        self.assertIn('review cadence', row['error'])
        self.assertEqual(row['role'], 'Reviewer')

    def test_owned_partners_provider_and_project_mismatches_refused(self):
        original = json.loads(self.path.read_text())
        for changes in ({'owned': True, 'native_launch': 'launcher', 'request_id': 'old'},
                        {'provider': 'codex'}, {'project': '/tmp'}):
            agent.atomic_json(self.path, {**original, **changes})
            before = self.path.read_bytes()
            with self.identity(self.new):
                with self.assertRaises(ValueError):
                    self.app.adopt('claude', 'partner', self.old, confirm=True)
            with self.identity(self.old):
                with self.assertRaises(ValueError):
                    self.app.handoff('claude', 'partner', 'handoff.md')
            self.assertEqual(self.path.read_bytes(), before)

    def test_unverified_self_cannot_replace_and_plain_pair_still_refuses(self):
        before = self.path.read_bytes()
        with patch.object(self.app, 'identity', side_effect=agent.Unavailable('Identity unresolved')):
            with self.assertRaises(agent.Unavailable):
                self.app.adopt('claude', 'partner', self.old, confirm=True)
        with patch.object(agent, 'live_target'):
            with self.assertRaisesRegex(ValueError, 'another session'):
                self.app.pair('claude', self.new, 'partner')
        self.assertEqual(self.path.read_bytes(), before)

    def test_competing_replacements_have_one_winner(self):
        barrier = threading.Barrier(2)
        results = []
        def run(sid):
            app = agent.Agent(self.temp.name)
            def identity(provider):
                barrier.wait(timeout=5)
                return {'id': sid}
            app.identity = identity
            try:
                results.append(('ok', app.adopt('claude', 'partner', self.old, confirm=True)['id']))
            except ValueError:
                results.append(('refused', sid))
        ids = [self.new, str(uuid.uuid4())]
        threads = [threading.Thread(target=run, args=(sid,)) for sid in ids]
        for thread in threads: thread.start()
        for thread in threads: thread.join(timeout=10)
        self.assertTrue(all(not t.is_alive() for t in threads))
        self.assertEqual(sorted(x[0] for x in results), ['ok', 'refused'])
        winner = next(sid for status, sid in results if status == 'ok')
        self.assertEqual(json.loads(self.path.read_text())['id'], winner)

    def test_handoff_path_escape_and_missing_binding_never_create_a_store(self):
        before = self.path.read_bytes()
        with self.identity(self.old):
            with self.assertRaises(ValueError):
                self.app.handoff('claude', 'partner', '../elsewhere.md')
            with self.assertRaises(agent.Unavailable):
                self.app.handoff('claude', 'missing', 'handoff.md')
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse((self.path.parent / 'missing.json').exists())

    def test_failed_atomic_replace_leaves_prior_binding_and_designation_intact(self):
        self.prepare()
        before = self.path.read_bytes()
        with self.identity(self.new), patch.object(agent.os, 'replace', side_effect=OSError('fixture failure')):
            with self.assertRaises(OSError):
                self.app.adopt('claude', 'partner', self.old, 'handoff.md')
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.glob('*.tmp')), [])

    def test_new_ask_uses_replacement_and_no_launch_privileges(self):
        import contextlib, io
        with self.identity(self.new):
            self.app.adopt('claude', 'partner', self.old, confirm=True)
        argv = ['agent.py', '--project', str(self.app.root), 'ask', '--alias', 'partner',
                '--prompt-file', str(self.record), '--role', 'Read-only reviewer']
        with patch.object(sys, 'argv', argv), patch.object(agent.Agent, 'ask', return_value={}) as ask:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(agent.main(), 0)
        self.assertEqual(ask.call_args.args[:2], ('claude', self.new))
        self.assertIs(ask.call_args.kwargs['owned_partner'], False)


class SessionIdentityTests(unittest.TestCase):
    def test_ongoing_role_is_private_reused_and_explicitly_updated_without_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            sid = str(uuid.uuid4())
            with patch.object(agent, 'live_target'), patch.object(app, 'ask', side_effect=AssertionError('No dispatch')):
                first = app.pair('codex', sid, 'partner', ' Independent reviewer ')
                self.assertEqual(first['partner_role'], 'Independent reviewer')
                self.assertEqual(app.pair('codex', sid, 'partner'), first)
                changed = app.pair('codex', sid, 'partner', 'Implementation partner')
                self.assertEqual(changed['partner_role'], 'Implementation partner')
                self.assertEqual({k: v for k, v in changed.items() if k != 'partner_role'},
                                 {k: v for k, v in first.items() if k != 'partner_role'})
                with self.assertRaisesRegex(ValueError, 'another session'):
                    app.pair('codex', str(uuid.uuid4()), 'partner', 'Reviewer')
            with patch.object(agent, 'codex_sessions', return_value=[]), patch.object(agent, 'claude_sessions', return_value=[]):
                self.assertEqual(app.list()['partners'][0]['partner_role'], 'Implementation partner')
            self.assertEqual(subprocess.check_output(['git', 'status', '--porcelain'], cwd=directory, text=True), '')

    def test_invalid_roles_and_worker_roles_fail_before_side_effects(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            with patch.object(agent, 'live_target', side_effect=AssertionError('No native probe')):
                for role in ('', '  ', 1):
                    with self.assertRaises(ValueError):
                        app.pair('codex', str(uuid.uuid4()), 'partner', role)
                    with self.assertRaises(ValueError):
                        app.start('codex', 'partner', 'partner', '/missing', 'One job', partner_role=role)
                with self.assertRaisesRegex(ValueError, 'worker assignment'):
                    app.start('claude', 'worker', 'worker', '/missing', 'One job', partner_role='Reviewer')
            self.assertFalse(app.state.exists())

    def test_uncertain_partner_launch_retains_ongoing_role(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            prompt = Path(directory) / 'prompt.md'
            prompt.write_text('Review the implementation, no edits.')
            with patch.object(agent, 'codex_home', return_value=Path(directory)), \
                 patch.object(agent, 'command', side_effect=agent.Unavailable('native offline')):
                with self.assertRaises(agent.Unavailable):
                    app.start('codex', 'partner', 'review', prompt, 'First review', partner_role='Independent reviewer')
            saved = agent.read_json(app.state / 'partners/review.json')
            self.assertEqual(saved['partner_role'], 'Independent reviewer')
            self.assertEqual(saved['status'], 'start-uncertain')

    def test_review_cadence_is_stored_replaced_and_kept_across_single_field_updates(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            sid = str(uuid.uuid4())
            path = app.state / 'partners/partner.json'
            with patch.object(agent, 'live_target'), patch.object(app, 'ask', side_effect=AssertionError('No dispatch')):
                first = app.pair('codex', sid, 'partner', 'Reviewer', ['end', 'checkpoints', 'end'])
                self.assertEqual(first['review_cadence'], ['end', 'checkpoints'])
                self.assertEqual(agent.read_json(path), first)
                self.assertEqual(app.pair('codex', sid, 'partner'), first)
                replaced = app.pair('codex', sid, 'partner', review_cadence=['before-push'])
                self.assertEqual((replaced['review_cadence'], replaced['partner_role']), (['before-push'], 'Reviewer'))
                role_only = app.pair('codex', sid, 'partner', 'Implementation partner')
                self.assertEqual((role_only['review_cadence'], role_only['partner_role']),
                                 (['before-push'], 'Implementation partner'))
                cadence_only = app.pair('codex', sid, 'partner', review_cadence=['on-request'])
                self.assertEqual((cadence_only['review_cadence'], cadence_only['partner_role']),
                                 (['on-request'], 'Implementation partner'))
                self.assertEqual(agent.read_json(path), cadence_only)
            self.assertEqual(subprocess.check_output(['git', 'status', '--porcelain'], cwd=directory, text=True), '')

    def test_validator_preserves_given_order_and_removes_duplicates(self):
        self.assertEqual(agent.REVIEW_CADENCES, ('checkpoints', 'before-push', 'end', 'on-request'))
        self.assertEqual(agent.validate_review_cadence(['end', 'before-push', 'end', 'checkpoints']),
                         ['end', 'before-push', 'checkpoints'])
        self.assertEqual(agent.validate_review_cadence(['on-request', 'on-request']), ['on-request'])
        for value, message in ((['weekly'], 'Unknown review cadence'), (['on-request', 'end'], 'on-request'),
                               ([], 'nonempty list'), ('end', 'nonempty list'), (['end', 1], 'nonempty list'),
                               (('end',), 'nonempty list')):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, message):
                    agent.validate_review_cadence(value)

    def test_invalid_cadences_and_worker_cadence_fail_before_side_effects(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            with patch.object(agent, 'live_target', side_effect=AssertionError('No native probe')), \
                 patch.object(agent, 'command', side_effect=AssertionError('No launch')):
                for cadence in (['weekly'], ['on-request', 'end'], [], 'end', ['end', 1]):
                    with self.subTest(cadence=cadence):
                        with self.assertRaises(ValueError):
                            app.pair('codex', str(uuid.uuid4()), 'partner', 'Reviewer', cadence)
                        with self.assertRaises(ValueError):
                            app.start('codex', 'partner', 'partner', '/missing', 'One job',
                                      partner_role='Reviewer', review_cadence=cadence)
                with self.assertRaisesRegex(ValueError, 'A review cadence is not a worker assignment'):
                    app.start('claude', 'worker', 'worker', '/missing', 'One job', review_cadence=['end'])
            self.assertFalse(app.state.exists())

    def test_partner_launch_keeps_cadence_in_reservation_and_final_record(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            prompt = Path(directory) / 'prompt.md'
            prompt.write_text('Review the implementation, no edits.')
            with patch.object(agent, 'codex_home', return_value=Path(directory)), \
                 patch.object(agent, 'command', side_effect=agent.Unavailable('native offline')):
                with self.assertRaises(agent.Unavailable):
                    app.start('codex', 'partner', 'review', prompt, 'First review',
                              review_cadence=['before-push'])
            saved = agent.read_json(app.state / 'partners/review.json')
            self.assertEqual((saved['status'], saved['review_cadence']), ('start-uncertain', ['before-push']))
            from unittest.mock import MagicMock
            rpc = MagicMock()
            rpc.__enter__.return_value = rpc
            rpc.call.return_value = {'thread': {'id': str(uuid.uuid4())}, 'model': 'fixture'}
            with patch.object(agent, 'codex_home', return_value=Path(directory)), \
                 patch.object(agent, 'command', return_value=''), \
                 patch.object(agent, 'RPC', return_value=rpc), \
                 patch.object(app, 'ask', return_value={}):
                result = app.start('codex', 'partner', 'second', prompt, 'First review',
                                   partner_role='Reviewer', review_cadence=['checkpoints', 'end'])
            self.assertEqual(result['partner']['review_cadence'], ['checkpoints', 'end'])
            self.assertEqual(agent.read_json(app.state / 'partners/second.json')['review_cadence'],
                             ['checkpoints', 'end'])

    def test_cli_threads_repeatable_review_cadence_to_pair_and_start(self):
        import contextlib, io
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            sid = str(uuid.uuid4())
            pair = ['agent.py', '--project', directory, 'pair', '--provider', 'codex', '--session', sid,
                    '--alias', 'partner', '--review-cadence', 'before-push', '--review-cadence', 'end']
            start = ['agent.py', '--project', directory, 'start', '--provider', 'codex', '--kind', 'partner',
                     '--alias', 'partner', '--prompt-file', '/missing', '--role', 'Job',
                     '--review-cadence', 'checkpoints']
            plain = ['agent.py', '--project', directory, 'pair', '--provider', 'codex', '--session', sid,
                     '--alias', 'partner', '--partner-role', 'Reviewer']
            with patch.object(agent.Agent, 'pair', return_value={}) as paired, \
                 patch.object(agent.Agent, 'start', return_value={}) as started, \
                 contextlib.redirect_stdout(io.StringIO()):
                for argv in (pair, start, plain):
                    with patch.object(sys, 'argv', argv):
                        self.assertEqual(agent.main(), 0)
            self.assertEqual(paired.call_args_list[0].args, ('codex', sid, 'partner', None, ['before-push', 'end']))
            self.assertEqual(paired.call_args_list[1].args, ('codex', sid, 'partner', 'Reviewer', None))
            self.assertEqual(started.call_args.args[-1], ['checkpoints'])

    def test_aliases_match_exact_provider_and_id_not_an_old_title(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            sid, other = str(uuid.uuid4()), str(uuid.uuid4())
            with patch.object(agent, 'live_target'):
                app.pair('codex', sid, 'build-partner')
            binding = app.state / 'partners' / 'build-partner.json'
            before = binding.read_bytes()
            codex = [{'provider': 'codex', 'id': sid, 'name': 'Old setup task', 'status': 'activity unknown'},
                     {'provider': 'codex', 'id': other, 'name': 'Old setup task', 'status': 'activity unknown'}]
            claude = [{'provider': 'claude', 'id': sid, 'name': 'Old setup task', 'status': 'idle'}]
            with patch.object(agent, 'codex_sessions', return_value=codex), \
                 patch.object(agent, 'claude_sessions', return_value=claude), \
                 patch.object(agent, 'transcript', side_effect=AssertionError('Discovery must not read history')):
                rows = app.list()['sessions']
            target = next(row for row in rows if row['provider'] == 'codex' and row['id'] == sid)
            self.assertEqual(target['partner_aliases'], ['build-partner'])
            self.assertEqual(target['name'], 'Old setup task')
            self.assertEqual(target['status'], 'activity unknown')
            self.assertTrue(all(row['partner_aliases'] == [] for row in rows if row is not target))
            self.assertEqual(binding.read_bytes(), before)

    def test_multiple_aliases_group_under_one_session_and_offline_partner_stays_offline(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            sid, offline = str(uuid.uuid4()), str(uuid.uuid4())
            with patch.object(agent, 'live_target'):
                for alias in ('review-partner', 'build-partner'):
                    app.pair('claude', sid, alias)
                app.pair('claude', offline, 'old-partner')
            with patch.object(agent, 'codex_sessions', return_value=[]), \
                 patch.object(agent, 'claude_sessions', return_value=[{'provider': 'claude', 'id': sid, 'status': 'idle'}]):
                result = app.list()
            self.assertEqual(len(result['sessions']), 1)
            self.assertEqual(result['sessions'][0]['partner_aliases'], ['build-partner', 'review-partner'])
            old = next(row for row in result['partners'] if row['alias'] == 'old-partner')
            self.assertEqual(old['live_status'], 'not listed')

    def test_unpaired_discovery_creates_no_state(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            app = agent.Agent(directory)
            with patch.object(agent, 'codex_sessions', return_value=[]), \
                 patch.object(agent, 'claude_sessions', return_value=[{'provider': 'claude', 'id': str(uuid.uuid4()), 'status': 'idle'}]):
                self.assertEqual(app.list()['sessions'][0]['partner_aliases'], [])
            self.assertFalse(app.state.exists())


class PartnersReaderTests(unittest.TestCase):
    """`partners` reads private bindings only and reports each one, valid or not."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        subprocess.run(['git', 'init', '-q', temp.name], check=True)
        self.app = agent.Agent(temp.name)

    def bind(self, alias, provider, sid, **fields):
        path = self.app.folder('partners') / (alias + '.json')
        agent.atomic_json(path, {'alias': alias, 'provider': provider, 'id': sid,
                                 'project': str(self.app.root), **fields})
        return path

    def run_partners(self, project=None):
        import contextlib, io
        original = agent.command
        def git_only(args, cwd=None, timeout=30):
            if args[:1] != ['git']:
                raise AssertionError('No provider CLI: ' + args[0])
            return original(args, cwd, timeout)
        probe = AssertionError('partners must not probe native sessions')
        out, err = io.StringIO(), io.StringIO()
        argv = ['agent.py', '--project', project or str(self.app.root), 'partners']
        with patch.object(sys, 'argv', argv), \
             patch.object(agent, 'command', side_effect=git_only), \
             patch.object(agent, 'live_target', side_effect=probe), \
             patch.object(agent, 'claude_sessions', side_effect=probe), \
             patch.object(agent, 'codex_sessions', side_effect=probe), \
             patch.object(agent, 'store_row', side_effect=probe), \
             patch.object(agent, 'transcript', side_effect=probe), \
             patch.object(agent, 'send_claude', side_effect=probe), \
             patch.object(agent, 'RPC', side_effect=probe), \
             patch.object(agent.socket, 'socket', side_effect=probe), \
             patch.object(agent.sqlite3, 'connect', side_effect=probe), \
             contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = agent.main()
        return code, out.getvalue(), err.getvalue()

    def test_two_valid_bindings_in_alias_order_with_exact_rows_and_no_probes(self):
        review, build = str(uuid.uuid4()), str(uuid.uuid4())
        with patch.object(agent, 'live_target'):
            self.app.pair('codex', review, 'zeta-review', 'Independent reviewer', ['before-push', 'end'])
            self.app.pair('claude', build, 'alpha-build')
        folder = self.app.state / 'partners'
        before = sorted((p.name, p.read_bytes()) for p in folder.iterdir())
        code, out, err = self.run_partners()
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(json.loads(out), {'partners': [
            {'alias': 'alpha-build', 'provider': 'claude', 'kind': 'partner', 'role': None,
             'review_cadence': None, 'valid': True, **FRESH_ACTIVITY},
            {'alias': 'zeta-review', 'provider': 'codex', 'kind': 'partner', 'role': 'Independent reviewer',
             'review_cadence': ['before-push', 'end'], 'valid': True, **FRESH_ACTIVITY}]})
        self.assertNotIn(review, out)
        self.assertNotIn(build, out)
        self.assertEqual(sorted((p.name, p.read_bytes()) for p in folder.iterdir()), before)

    def test_one_malformed_cadence_is_an_invalid_row_and_the_listing_still_exits_zero(self):
        self.bind('build', 'codex', str(uuid.uuid4()), partner_role='Implementation partner',
                  review_cadence=['end'])
        self.bind('review', 'claude', str(uuid.uuid4()), partner_role='Reviewer',
                  review_cadence=['on-request', 'end'])
        code, out, err = self.run_partners()
        self.assertEqual((code, err), (0, ''))
        build, review = json.loads(out)['partners']
        self.assertEqual(build, {'alias': 'build', 'provider': 'codex', 'kind': 'partner',
                                 'role': 'Implementation partner', 'review_cadence': ['end'], 'valid': True,
                                 **FRESH_ACTIVITY})
        self.assertEqual(set(review), {'alias', 'provider', 'kind', 'role', 'review_cadence', 'valid', 'error',
                                       *INVALID_ACTIVITY})
        self.assertEqual({key: review[key] for key in INVALID_ACTIVITY}, INVALID_ACTIVITY)
        self.assertEqual((review['alias'], review['provider'], review['role']), ('review', 'claude', 'Reviewer'))
        self.assertFalse(review['valid'])
        self.assertIsNone(review['review_cadence'])
        self.assertIn('review cadence', review['error'])

    def test_each_malformed_binding_is_its_own_row(self):
        sid = str(uuid.uuid4())
        self.bind('good', 'codex', sid, review_cadence=['checkpoints'], kind='partner', owned=True)
        self.bind('no-provider', 'codex', sid).write_text(json.dumps({'alias': 'no-provider', 'id': sid,
                                                                     'project': str(self.app.root)}))
        self.bind('elsewhere', 'codex', sid, project='/tmp')
        self.bind('number-role', 'codex', sid, partner_role=3)
        for alias, cadence in (('text-cadence', 'end'), ('unknown-cadence', ['weekly']), ('empty-cadence', [])):
            self.bind(alias, 'claude', sid, review_cadence=cadence)
        (self.app.state / 'partners/broken.json').write_text('{not json')
        (self.app.state / 'partners/list.json').write_text('[]')
        code, out, err = self.run_partners()
        self.assertEqual((code, err), (0, ''))
        rows = json.loads(out)['partners']
        self.assertEqual([row['alias'] for row in rows], sorted(row['alias'] for row in rows))
        by_alias = {row['alias']: row for row in rows}
        self.assertEqual(set(by_alias), {'good', 'no-provider', 'elsewhere', 'number-role', 'text-cadence',
                                         'unknown-cadence', 'empty-cadence', 'broken', 'list'})
        self.assertTrue(by_alias.pop('good')['valid'])
        for alias, row in by_alias.items():
            with self.subTest(alias=alias):
                self.assertFalse(row['valid'])
                self.assertTrue(row['error'])
                self.assertIsNone(row['review_cadence'])
        self.assertIsNone(by_alias['number-role']['role'])
        self.assertEqual(by_alias['elsewhere']['provider'], 'codex')
        self.assertNotIn(str(self.app.state), out)

    def test_binding_without_a_session_id_is_an_invalid_row(self):
        request = str(uuid.uuid4())
        agent.atomic_json(self.app.folder('partners') / 'pending.json', {
            'alias': 'pending', 'provider': 'codex', 'project': str(self.app.root),
            'status': 'start-uncertain', 'request_id': request,
            'partner_role': 'Independent reviewer', 'review_cadence': ['before-push']})
        code, out, err = self.run_partners()
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(json.loads(out), {'partners': [
            {'alias': 'pending', 'provider': 'codex', 'kind': 'partner', 'role': 'Independent reviewer',
             'review_cadence': None, 'valid': False, 'error': 'Binding has no confirmed session yet',
             **INVALID_ACTIVITY}]})
        self.assertNotIn(request, out)
        self.assertNotIn('"id"', out)

    def test_worker_kind_and_noncanonical_session_ids_are_invalid_rows(self):
        sid = str(uuid.uuid4())
        self.bind('worker', 'codex', sid, kind='worker', partner_role='Reviewer', review_cadence=['end'])
        self.bind('number-id', 'claude', 1, partner_role='Reviewer', review_cadence=['end'])
        self.bind('upper-id', 'claude', sid.upper(), kind='partner', review_cadence=['end'])
        self.bind('brace-id', 'codex', '{' + sid + '}', review_cadence=['end'])
        code, out, err = self.run_partners()
        self.assertEqual((code, err), (0, ''))
        rows = {row['alias']: row for row in json.loads(out)['partners']}
        expected = {'worker': ('codex', 'worker', 'Reviewer', 'Binding is not a partner'),
                    'number-id': ('claude', 'partner', 'Reviewer', 'Invalid binding session ID'),
                    'upper-id': ('claude', 'partner', None, 'Invalid binding session ID'),
                    'brace-id': ('codex', 'partner', None, 'Invalid binding session ID')}
        self.assertEqual(set(rows), set(expected))
        for alias, (provider, kind, role, error) in expected.items():
            with self.subTest(alias=alias):
                self.assertEqual(rows[alias], {'alias': alias, 'provider': provider, 'kind': kind, 'role': role,
                                               'review_cadence': None, 'valid': False, 'error': error,
                                               **INVALID_ACTIVITY})
        self.assertNotIn(sid, out.lower())

    def test_store_failures_are_nonzero_and_an_unpaired_project_is_empty(self):
        code, out, err = self.run_partners()
        self.assertEqual((code, json.loads(out), err), (0, {'partners': []}, ''))
        self.assertFalse(self.app.state.exists())
        elsewhere = Path(self.app.root) / 'elsewhere'
        elsewhere.mkdir()
        self.app.state.mkdir()
        (self.app.state / 'partners').symlink_to(elsewhere, target_is_directory=True)
        code, out, err = self.run_partners()
        self.assertEqual((code, out), (2, ''))
        self.assertIn('agent:', err)
        with tempfile.TemporaryDirectory() as outside:
            code, out, err = self.run_partners(outside)
        self.assertEqual((code, out), (2, ''))

    def test_arrival_treats_a_malformed_cadence_like_a_malformed_role(self):
        me, peer = str(uuid.uuid4()), str(uuid.uuid4())
        self.bind('self-role', 'claude', me, partner_role='Closeout reviewer')
        cases = [('role', {'partner_role': 3}),
                 ('cadence-mixed', {'partner_role': 'Implementation partner', 'review_cadence': ['on-request', 'end']}),
                 ('cadence-text', {'partner_role': 'Implementation partner', 'review_cadence': 'end'})]
        with patch.object(self.app, 'identity', return_value={'id': me, 'provider': 'claude'}), \
             patch.object(agent, 'live_target', return_value={'id': peer}):
            for name, fields in cases:
                with self.subTest(case=name):
                    path = self.bind('build', 'codex', peer, **fields)
                    with self.assertRaisesRegex(ValueError, '^Invalid'):
                        self.app.notice_binding(path)
                    with patch.object(self.app, 'send_codex') as send:
                        explicit = self.app.arrival('claude', ['build'], 'self-role')
                        fresh = self.app.arrival('claude', None, 'self-role')
                    send.assert_not_called()
                    self.assertEqual(explicit['team'][1]['status'], 'notice-unavailable')
                    self.assertTrue(explicit['team'][1]['error'].startswith('Invalid'))
                    self.assertEqual(fresh['team'][1]['status'], 'notice-unavailable')
                    self.assertTrue(fresh['team'][1]['error'].startswith('Invalid'))
            self.bind('build', 'codex', peer, partner_role='Implementation partner', review_cadence=['before-push'])
            def send(sid, prompt, request, record, owned_partner, before_send=None):
                record['status'] = 'submitted-unconfirmed'
            with patch.object(self.app, 'send_codex', side_effect=send) as sent:
                result = self.app.arrival('claude', ['build'], 'self-role')
            self.assertEqual(sent.call_count, 1)
            self.assertEqual(result['team'][1]['status'], 'submitted-unconfirmed')
        # Only the well-formed binding produced a notice record.
        self.assertEqual(len(list((self.app.state / 'requests').glob('*.json'))), 1)


    def test_printed_result_omits_native_log_bytes(self):
        # A request record keeps a sample of the partner's native log to detect
        # rewrites; that sample is private evidence, never controller output.
        import contextlib, io
        record = {'request_id': 'r1', 'status': 'reply-received', 'log': '/private/log',
                  'offset': 10, 'inode': 7, 'tail': '6c6f672062797465', 'prompt': 'secret'}
        out = io.StringIO()
        argv = ['agent.py', '--project', str(self.app.root), 'status', 'r1']
        with patch.object(sys, 'argv', argv), \
             patch.object(agent.Agent, 'status', return_value=record), \
             contextlib.redirect_stdout(out):
            code = agent.main()
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue()), {'request_id': 'r1', 'status': 'reply-received'})
        self.assertNotIn('6c6f672062797465', out.getvalue())


DAY = 24 * 3600


class StaleFixture(unittest.TestCase):
    """Bindings with set ages and request records with set times; no tests of its own."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        subprocess.run(['git', 'init', '-q', temp.name], check=True)
        self.app = agent.Agent(temp.name)
        self.now = 2_000_000_000.0
        self.sid = str(uuid.uuid4())

    def bind(self, alias='build', provider='codex', sid=None, age=0, **fields):
        path = self.app.folder('partners') / (alias + '.json')
        agent.atomic_json(path, {'alias': alias, 'provider': provider, 'id': sid or self.sid,
                                 'project': str(self.app.root), **fields})
        os.utime(path, (self.now - age, self.now - age))
        return path

    def request(self, status, created, received=None, provider='codex', sid=None, **fields):
        request = str(uuid.uuid4())
        record = {'request_id': request, 'provider': provider, 'session': sid or self.sid,
                  'project': str(self.app.root), 'status': status, 'created_at': self.now - created,
                  **fields}
        if received is not None:
            record['received_at'] = self.now - received
        agent.atomic_json(self.app.folder('requests') / (request + '.json'), record)
        return request

    def row(self, alias='build'):
        rows = {row['alias']: row for row in self.app.partners(now=self.now)['partners']}
        return rows[alias]


class StalenessTests(StaleFixture):
    """`partners` rows say when a binding last asked and heard back, and whether it is stale."""

    def test_last_request_and_reply_come_from_matching_requests_and_exclude_notices(self):
        self.bind(age=30 * DAY)
        self.request('reply-received', 3 * DAY, received=2 * DAY)
        self.request('reply-received', 5 * DAY, received=4 * DAY)
        self.request('queued', 3600)
        # A notice is not contact: newer, and even marked replied, it changes nothing.
        self.request('reply-received', 60, received=30, kind='arrival-notice')
        self.request('submitted-unconfirmed', 3 * DAY, kind='arrival-notice', reply_expected=False)
        # Other sessions, providers and projects are not this binding's activity.
        self.request('reply-received', 10, received=5, sid=str(uuid.uuid4()))
        self.request('reply-received', 10, received=5, provider='claude')
        self.request('reply-received', 10, received=5, project=str(self.app.root / 'elsewhere'))
        row = self.row()
        self.assertEqual(row, {'alias': 'build', 'provider': 'codex', 'kind': 'partner', 'role': None,
                               'review_cadence': None, 'valid': True,
                               'last_request_at': self.now - 3600, 'last_reply_at': self.now - 2 * DAY,
                               'stale': False, 'stale_reason': None})
        self.assertNotIn(self.sid, json.dumps(self.app.partners(now=self.now)))

    def test_an_unreadable_or_malformed_record_marks_staleness_incomplete(self):
        self.bind(age=30 * DAY)
        self.bind('broken', sid=str(uuid.uuid4())).write_text('{not json')
        self.request('reply-received', 3 * DAY, received=2 * DAY)
        folder = self.app.state / 'requests'
        bad = {'unreadable': lambda path: path.write_text('{not json'),
               'symlink': lambda path: path.symlink_to(folder / 'missing'),
               'not an object': lambda path: path.write_text('[]'),
               'no session': lambda path: path.write_text(json.dumps(
                   {'provider': 'codex', 'project': str(self.app.root), 'status': 'queued', 'created_at': 1})),
               'bad times': lambda path: path.write_text(json.dumps(
                   {'provider': 'codex', 'session': self.sid, 'project': str(self.app.root),
                    'status': 'reply-received', 'created_at': 'yesterday', 'received_at': True})),
               'unknown status': lambda path: path.write_text(json.dumps(
                   {'provider': 'codex', 'session': self.sid, 'project': str(self.app.root),
                    'status': 'answered', 'created_at': self.now - 60})),
               'unknown kind': lambda path: path.write_text(json.dumps(
                   {'kind': 'reminder', 'provider': 'codex', 'session': self.sid,
                    'project': str(self.app.root), 'status': 'queued', 'created_at': self.now - 60})),
               'notice without session': lambda path: path.write_text(json.dumps(
                   {'kind': 'arrival-notice', 'provider': 'codex', 'project': str(self.app.root),
                    'status': 'submitted-unconfirmed', 'created_at': self.now - 60})),
               'notice without time': lambda path: path.write_text(json.dumps(
                   {'kind': 'arrival-notice', 'provider': 'codex', 'session': self.sid,
                    'project': str(self.app.root), 'status': 'submitted-unconfirmed'}))}
        for case, write in bad.items():
            with self.subTest(case=case):
                path = folder / (str(uuid.uuid4()) + '.json')
                write(path)
                row = self.row()
                # Computed fields stay; the flag says they may be wrong.
                self.assertEqual((row['stale'], row['last_reply_at'], row['stale_incomplete']),
                                 (False, self.now - 2 * DAY, True))
                self.assertNotIn('stale_incomplete', self.row('broken'))
                path.unlink()
        self.assertNotIn('stale_incomplete', self.row())

    def test_every_written_status_and_a_well_formed_notice_are_complete(self):
        self.bind()
        for status in agent.REQUEST_STATUSES:
            self.request(status, 60, received=30)
            self.request(status, 60, kind='arrival-notice', reply_expected=False)
        self.assertNotIn('stale_incomplete', self.row())

    def test_stale_when_the_last_reply_is_older_than_fourteen_days(self):
        self.bind()  # a freshly written binding does not excuse an old reply
        self.request('reply-received', 20 * DAY, received=15 * DAY)
        row = self.row()
        self.assertTrue(row['stale'])
        self.assertEqual(row['stale_reason'], 'no reply in over 14 days')
        self.assertEqual(row['last_reply_at'], self.now - 15 * DAY)

    def test_never_replied_is_judged_by_the_binding_age(self):
        self.bind('old', age=15 * DAY)
        self.bind('young', sid=str(uuid.uuid4()), age=13 * DAY)
        self.bind('asked-old', sid=str(uuid.uuid4()), age=15 * DAY)
        self.request('delivery-uncertain', DAY, sid=agent.read_json(
            self.app.state / 'partners/asked-old.json')['id'])
        old, young, asked = self.row('old'), self.row('young'), self.row('asked-old')
        self.assertEqual((old['stale'], old['stale_reason']),
                         (True, 'never replied; binding over 14 days old'))
        self.assertIsNone(old['last_request_at'])
        self.assertEqual((young['stale'], young['stale_reason']), (False, None))
        self.assertTrue(asked['stale'])
        self.assertEqual(asked['last_request_at'], self.now - DAY)
        self.assertIsNone(asked['last_reply_at'])

    def test_a_contribution_unconfirmed_over_twenty_four_hours_after_the_last_reply_is_stale(self):
        self.bind()
        self.request('reply-received', 31 * 3600, received=30 * 3600)
        self.request('submitted-unconfirmed', 23 * 3600)
        self.assertEqual((self.row()['stale'], self.row()['stale_reason']), (False, None))
        self.request('submitted-unconfirmed', 25 * 3600)
        row = self.row()
        self.assertTrue(row['stale'])
        self.assertEqual(row['stale_reason'], 'a request has gone unconfirmed for over 24 hours')

    def test_a_reply_after_an_old_unconfirmed_request_clears_it(self):
        # Stored status is never repolled; a later reply shows the partner answers.
        self.bind()
        self.request('submitted-unconfirmed', 3 * DAY)
        row = self.row()
        self.assertEqual((row['stale'], row['stale_reason']),
                         (True, 'a request has gone unconfirmed for over 24 hours'))
        self.request('reply-received', 2 * 3600, received=3600)
        row = self.row()
        self.assertEqual((row['stale'], row['stale_reason']), (False, None))
        self.assertEqual(row['last_reply_at'], self.now - 3600)

    def test_both_reasons_are_named_together(self):
        self.bind(age=20 * DAY)
        self.request('submitted-unconfirmed', 2 * DAY)
        self.assertEqual(self.row()['stale_reason'],
                         'a request has gone unconfirmed for over 24 hours; '
                         'never replied; binding over 14 days old')

    def test_a_recent_reply_keeps_an_old_binding_fresh(self):
        self.bind(age=60 * DAY)
        self.request('reply-received', 13 * DAY + 3600, received=13 * DAY)
        row = self.row()
        self.assertEqual((row['stale'], row['stale_reason']), (False, None))

    def test_thresholds_are_module_constants(self):
        self.bind(age=3 * DAY)
        with patch.object(agent, 'STALE_REPLY_SECONDS', 2 * DAY):
            self.assertTrue(self.row()['stale'])
        self.assertFalse(self.row()['stale'])

    def test_invalid_rows_judge_nothing(self):
        self.bind('elsewhere', age=30 * DAY, project='/tmp')
        self.request('reply-received', 30 * DAY, received=30 * DAY)
        row = self.row('elsewhere')
        self.assertFalse(row['valid'])
        self.assertEqual({key: row[key] for key in INVALID_ACTIVITY}, INVALID_ACTIVITY)

    def test_listing_writes_nothing_and_creates_no_request_store(self):
        self.bind(age=30 * DAY)
        self.assertTrue(self.row()['stale'])
        self.assertFalse((self.app.state / 'requests').exists())


class RetireTests(StaleFixture):
    """`retire` moves a binding aside; it never deletes binding data."""

    def test_retire_moves_the_binding_with_retired_at_and_keeps_every_field(self):
        path = self.bind(partner_role='Reviewer', review_cadence=['end'])
        before = agent.read_json(path)
        result = self.app.retire('build', now=self.now)
        self.assertEqual(result, {'retired': 'build', 'path': 'partners-retired/build.json'})
        self.assertFalse(path.exists())
        target = self.app.state / 'partners-retired/build.json'
        self.assertEqual(agent.read_json(target), {**before, 'retired_at': self.now})
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(target.parent.stat().st_mode), 0o700)
        self.assertEqual(self.app.partners(now=self.now), {'partners': []})

    def test_repeat_missing_and_foreign_retirements_are_refused_without_changes(self):
        self.bind()
        self.app.retire('build', now=self.now)
        with self.assertRaisesRegex(ValueError, 'already retired'):
            self.app.retire('build')
        # Re-paired under the same name: the retired copy is never overwritten.
        again = self.bind()
        retired = (self.app.state / 'partners-retired/build.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'already retired'):
            self.app.retire('build')
        self.assertTrue(again.exists())
        self.assertEqual((self.app.state / 'partners-retired/build.json').read_bytes(), retired)
        with self.assertRaisesRegex(ValueError, 'No partner binding'):
            self.app.retire('missing')
        with self.assertRaisesRegex(ValueError, 'Alias must'):
            self.app.retire('../build')
        foreign = self.bind('foreign', project=str(self.app.root / 'elsewhere'))
        before = foreign.read_bytes()
        with self.assertRaisesRegex(ValueError, 'another project'):
            self.app.retire('foreign')
        self.assertEqual(foreign.read_bytes(), before)
        self.assertFalse((self.app.state / 'partners-retired/foreign.json').exists())

    def test_missing_alias_in_an_unpaired_project_creates_no_store(self):
        with self.assertRaisesRegex(ValueError, 'No partner binding'):
            self.app.retire('build')
        self.assertFalse(self.app.state.exists())

    def test_a_young_launch_in_progress_is_not_retired_but_an_old_one_is(self):
        for status in agent.LAUNCH_STATES:
            with self.subTest(status=status):
                path = self.bind('launching', age=600, status=status, request_id=str(uuid.uuid4()))
                before = path.read_bytes()
                with self.assertRaisesRegex(ValueError, '^Launch may still be in progress; retry after an hour$'):
                    self.app.retire('launching', now=self.now)
                self.assertEqual(path.read_bytes(), before)
                self.assertFalse((self.app.state / 'partners-retired/launching.json').exists())
        self.bind('settled', age=2 * 3600, status='start-uncertain', request_id=str(uuid.uuid4()))
        self.assertEqual(self.app.retire('settled', now=self.now)['retired'], 'settled')
        self.bind('started', age=60, status='started')
        self.assertEqual(self.app.retire('started', now=self.now)['retired'], 'started')

    def launch(self, listing):
        prompt = Path(self.app.root) / 'prompt.md'
        prompt.write_text('Review the change, no edits.')
        sid = str(uuid.uuid4())
        rows = iter([[], [{'id': sid, 'provider': 'claude', 'pid': 321, 'cwd': str(self.app.root)}]])
        def sessions(root):
            listing()
            return next(rows)
        with patch.object(agent, 'claude_sessions', side_effect=sessions), \
             patch.object(agent, 'command', return_value='backgrounded \u00b7 ' + sid[:8]), \
             patch.object(self.app, 'status', return_value={'status': 'submitted-unconfirmed'}):
            return self.app.start('claude', 'partner', 'partner', prompt, 'Reviewer')

    def test_a_binding_retired_during_its_launch_is_not_recreated(self):
        path = self.app.state / 'partners/partner.json'
        def retire_once():
            if path.exists() and not (self.app.state / 'partners-retired/partner.json').exists():
                old = agent.time.time() - 2 * 3600  # past the launch guard, as a slow launch would be
                os.utime(path, (old, old))
                self.app.retire('partner')
        with self.assertRaisesRegex(agent.Unavailable, 'retired during its launch'):
            self.launch(retire_once)
        self.assertFalse(path.exists())
        retired = agent.read_json(self.app.state / 'partners-retired/partner.json')
        self.assertEqual(retired['status'], 'start-uncertain')

    def test_an_earlier_retired_copy_does_not_block_a_new_launch_but_an_unreadable_one_does(self):
        folder = self.app.folder('partners-retired')
        agent.atomic_json(folder / 'partner.json', {'alias': 'partner', 'request_id': str(uuid.uuid4()),
                                                    'project': str(self.app.root), 'retired_at': self.now})
        result = self.launch(lambda: None)
        self.assertEqual(result['partner']['status'], 'started')
        self.assertEqual(agent.read_json(self.app.state / 'partners/partner.json')['status'], 'started')
        (self.app.state / 'partners/partner.json').unlink()
        (folder / 'partner.json').write_text('{not json')
        with self.assertRaisesRegex(agent.Unavailable, 'retired during its launch'):
            self.launch(lambda: None)

    def test_cli_retire_reports_a_store_relative_path_only(self):
        import contextlib, io
        self.bind()
        out = io.StringIO()
        argv = ['agent.py', '--project', str(self.app.root), 'retire', '--alias', 'build']
        with patch.object(sys, 'argv', argv), contextlib.redirect_stdout(out):
            code = agent.main()
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue()),
                         {'retired': 'build', 'path': 'partners-retired/build.json'})
        self.assertNotIn(str(self.app.state), out.getvalue())
        self.assertNotIn(self.sid, out.getvalue())


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.app = agent.Agent(self.root)
        self.sid = str(uuid.uuid4())
        self.rid = str(uuid.uuid4())
        self.log = self.root / 'native.jsonl'
        self.log.touch()
        self.target = {'id': self.sid, 'provider': 'claude', 'pid': os.getpid()}
        self.sent = []
        self.patches = [patch.object(agent, 'live_target', return_value=self.target),
                        patch.object(agent, 'transcript', return_value=self.log),
                        patch.object(agent, 'send_claude', side_effect=self.send)]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.tmp.cleanup()

    def test_status_of_an_unknown_request_names_it_and_leaves_the_store_untouched(self):
        unknown = str(uuid.uuid4())
        with self.assertRaises(agent.Unavailable) as caught:
            self.app.status(unknown)
        self.assertIn('No request ' + unknown, str(caught.exception))
        requests = self.app.folder('requests')
        self.assertEqual([p.name for p in requests.iterdir()] if requests.exists() else [], [])

    def send(self, root, target, request, prompt, **kwargs):
        self.sent.append((target, request, prompt))
        return 'submitted-unconfirmed'

    def ask(self, prompt='Inspect the agreed result. Do not edit.'):
        return self.app.ask('claude', self.sid, prompt, 'Reviewer', self.rid)

    def append(self, text, kind='assistant', mid=None):
        with self.log.open('a') as stream:
            message = {'content': [{'type': 'text', 'text': text}]}
            if mid is not None:
                message['id'] = mid
            stream.write(json.dumps({'type': kind, 'message': message}) + '\n')

    def answer(self, text='Finding: keep the complete qualification.', rid=None):
        begin, end = agent.markers(rid or self.rid)
        self.append(begin + text + end)

    def test_delivery_is_not_a_reply(self):
        self.assertEqual(self.ask()['status'], 'submitted-unconfirmed')
        self.assertEqual(self.app.wait(self.rid, 0)['status'], 'submitted-unconfirmed')
        self.assertEqual(len(self.sent), 1)

    def test_complete_answer_is_archived_and_survives_log_removal(self):
        self.ask()
        self.answer()
        result = self.app.status(self.rid)
        self.assertEqual(result['reply'], 'Finding: keep the complete qualification.')
        self.assertEqual(result['status'], 'reply-received')
        self.log.unlink()
        self.assertEqual(self.app.status(self.rid), result)

    def test_no_reply_from_user_text_or_other_request(self):
        self.ask()
        begin, end = agent.markers(self.rid)
        self.append(begin + 'Not an answer' + end, 'user')
        self.answer(rid=str(uuid.uuid4()))
        self.assertNotIn('reply', self.app.status(self.rid))

    def test_no_reply_from_prefix_or_partial_json(self):
        self.ask()
        begin, end = agent.markers(self.rid)
        self.append(begin + 'Cut short')
        with self.log.open('a') as stream:
            stream.write(json.dumps({'type': 'assistant', 'message': {
                'content': [{'type': 'text', 'text': begin + 'Complete' + end}]}}))
        self.assertNotIn('reply', self.app.status(self.rid))
        with self.log.open('a') as stream:
            stream.write('\n')
        self.assertEqual(self.app.status(self.rid)['reply'], 'Complete')

    def test_history_before_submission_is_not_consulted(self):
        self.answer('Old answer')
        self.ask()
        self.assertNotIn('reply', self.app.status(self.rid))
        self.answer('New answer')
        self.assertEqual(self.app.status(self.rid)['reply'], 'New answer')

    def test_complete_reply_across_assistant_events_preserves_ending(self):
        self.ask()
        begin, end = agent.markers(self.rid)
        self.append(begin + 'The finding is conditional', mid='m1')
        self.assertNotIn('reply', self.app.status(self.rid))
        self.append(' on the last qualification being retained.' + end, mid='m1')
        self.assertEqual(self.app.status(self.rid)['reply'],
                         'The finding is conditional on the last qualification being retained.')

    def test_codex_reply_across_native_message_items_is_complete(self):
        self.app.new_request('codex', self.sid, 'Job', 'Reviewer', self.rid, self.log)
        begin, end = agent.markers(self.rid)
        with self.log.open('a') as stream:
            for text in (begin + 'First half', ' and the qualifying second half.' + end):
                stream.write(json.dumps({'type': 'response_item', 'payload': {
                    'type': 'message', 'role': 'assistant', 'id': 'item-1',
                    'content': [{'type': 'output_text', 'text': text}]}}) + '\n')
        self.assertEqual(self.app.status(self.rid)['reply'], 'First half and the qualifying second half.')

    def test_split_reply_does_not_absorb_another_request_answer(self):
        self.ask()
        begin, end = agent.markers(self.rid)
        self.append(begin + 'First fragment')
        self.answer('Other answer', rid=str(uuid.uuid4()))
        self.append('Last fragment' + end)
        self.assertEqual(self.app.status(self.rid)['status'], 'observation-unavailable')

    def test_subdirectory_session_is_discovered_but_nested_repo_is_not(self):
        docs = self.root / 'docs'
        docs.mkdir()
        nested = self.root / 'nested'
        subprocess.run(['git', 'init', '-q', str(nested)], check=True)
        original = agent.command
        def commands(args, cwd=None):
            if args[:2] == ['claude', 'agents']:
                return json.dumps([{'sessionId': self.sid, 'cwd': str(docs), 'pid': 123},
                    {'sessionId': str(uuid.uuid4()), 'cwd': str(nested), 'pid': 456}])
            return original(args, cwd)
        with patch.object(agent, 'command', side_effect=commands):
            rows = agent.claude_sessions(self.root)
        self.assertEqual([row['pid'] for row in rows], [123])

    def test_codex_discovery_returns_partial_rows_and_normalized_status(self):
        from unittest.mock import MagicMock
        rpc = MagicMock()
        rpc.__enter__.return_value = rpc
        rpc.call.side_effect = [{'data': [self.sid, str(uuid.uuid4())], 'nextCursor': None},
            {'thread': {'cwd': str(self.root), 'status': {'type': 'active'}}},
            agent.Unavailable('Discovery deadline reached')]
        notes = {}
        with patch.object(agent, 'RPC', return_value=rpc) as constructor:
            rows = agent.codex_sessions(self.root, notes)
        self.assertEqual(rows[0]['status'], 'active')
        self.assertIn('Partial discovery', notes['codex'])
        self.assertIsInstance(constructor.call_args.kwargs['deadline'], float)

    def test_partner_retry_reports_alias_without_exposing_private_path(self):
        prompt = self.root / 'prompt.md'
        prompt.write_text('Actual job')
        self.app.pair('claude', self.sid, 'reviewer')
        with self.assertRaises(ValueError) as raised:
            self.app.start('claude', 'partner', 'reviewer', prompt, 'Reviewer')
        self.assertIn('Partner alias already used', str(raised.exception))
        self.assertNotIn(str(self.app.state), str(raised.exception))

    def test_same_request_never_queues_twice(self):
        self.ask()
        self.ask()
        self.assertEqual(len(self.sent), 1)
        with self.assertRaisesRegex(ValueError, 'different work'):
            self.ask('Different prompt')

    def test_uncertain_send_is_saved_and_not_retried(self):
        with patch.object(agent, 'send_claude', side_effect=OSError('connection lost')):
            result = self.ask()
        self.assertEqual(result['status'], 'delivery-uncertain')
        self.ask()
        self.assertEqual(self.sent, [])

    def test_unreachable_or_wrong_project_fails_before_submission(self):
        with patch.object(agent, 'live_target', side_effect=agent.Unavailable('wrong project')):
            with self.assertRaises(agent.Unavailable):
                self.ask()
        self.assertEqual(self.sent, [])
        self.assertFalse((self.app.state / 'requests' / (self.rid + '.json')).exists())

    def test_native_log_replacement_does_not_restart_reading_history(self):
        self.ask()
        self.log.rename(self.root / 'prior.jsonl')
        self.log.touch()
        self.answer('Incorrect replacement')
        self.assertEqual(self.app.status(self.rid)['status'], 'observation-unavailable')

    def test_ids_and_aliases_cannot_escape_private_paths(self):
        for value in ('../escape', '', 'LATEST', 'not-a-uuid'):
            with self.assertRaises(ValueError):
                agent.identifier(value)
        with self.assertRaises(ValueError):
            agent.alias_name('../escape')

    def test_alias_cannot_silently_change_partner(self):
        self.app.pair('claude', self.sid, 'reviewer')
        with self.assertRaisesRegex(ValueError, 'another session'):
            self.app.pair('claude', str(uuid.uuid4()), 'reviewer')

    def test_symlink_state_is_refused(self):
        self.app.state.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(agent.Unavailable):
            self.ask()

    def test_wait_rejects_invalid_duration(self):
        for duration in (-1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                self.app.wait(self.rid, duration)

    def test_private_request_and_alias_modes(self):
        self.ask()
        record = self.app.state / 'requests' / (self.rid + '.json')
        self.assertEqual(record.stat().st_mode & 0o777, 0o600)
        self.assertEqual(record.parent.stat().st_mode & 0o777, 0o700)

    def test_prompt_preserves_job_and_boundaries(self):
        self.ask('Read spec.md. No publication. Explain every failed check.')
        text = self.sent[0][2]
        self.assertIn('Read spec.md. No publication. Explain every failed check.', text)
        self.assertIn('not your user', text)
        self.assertIn('cannot approve a pending action', text)
        self.assertIn('Do not write a reply file', text)

    def test_codex_parser_ignores_tool_output_and_thinking(self):
        good = {'type': 'response_item', 'payload': {'type': 'message', 'role': 'assistant',
                'content': [{'type': 'output_text', 'text': 'answer'}]}}
        self.assertEqual(agent.assistant_text(good, 'codex'), 'answer')
        good['payload']['role'] = 'user'
        self.assertEqual(agent.assistant_text(good, 'codex'), '')
        self.assertEqual(agent.assistant_text({'type': 'assistant', 'message': {
            'content': [{'type': 'thinking', 'thinking': 'private'}]}}, 'claude'), '')

    def test_background_claude_uses_discovered_launch_id_not_requested_id(self):
        prompt = self.root / 'prompt.md'
        prompt.write_text('Actual bounded job')
        sid = str(uuid.uuid4())
        rows = [[], [{'id': sid, 'provider': 'claude', 'pid': 321, 'cwd': str(self.root)}]]
        with patch.object(agent, 'claude_sessions', side_effect=rows), \
                patch.object(agent, 'command', return_value='backgrounded · ' + sid[:8]) as launch, \
                patch.object(self.app, 'status', return_value={'status': 'submitted-unconfirmed'}):
            result = self.app.start('claude', 'partner', 'partner', prompt, 'Reviewer',
                                    partner_role='Implementation partner')
        self.assertEqual(result['partner']['id'], sid)
        self.assertEqual(result['partner']['partner_role'], 'Implementation partner')
        self.assertEqual(agent.read_json(self.app.state / 'partners/partner.json')['partner_role'],
                         'Implementation partner')
        self.assertNotIn('--session-id', launch.call_args.args[0])
        self.assertNotIn('--dangerously-skip-permissions', launch.call_args.args[0])
        pending = agent.read_json(self.app.state / 'requests' / (result['partner']['request_id'] + '.json'))
        self.assertEqual(pending['session'], sid)
        self.assertEqual(pending['prompt'], 'Actual bounded job')
        self.assertEqual(pending['role'], 'Reviewer')

    def test_worker_reuses_existing_runner_and_does_not_duplicate_alias(self):
        prompt = self.root / 'prompt.md'
        prompt.write_text('Review the implementation')
        with patch.object(agent, 'command', return_value='{"status":"starting"}') as run:
            result = self.app.start('claude', 'worker', 'review', prompt, 'Reviewer', model='chosen-model', effort='high')
            with self.assertRaisesRegex(ValueError, 'already used'):
                self.app.start('claude', 'worker', 'review', prompt, 'Reviewer')
        args = run.call_args.args[0]
        self.assertIn('conductor/scripts/ask.py', args[2])
        self.assertIn('--background', args)
        self.assertIn('--request-id', args)
        self.assertNotIn('--write', args)
        self.assertEqual(result['result']['status'], 'starting')
        self.assertEqual(run.call_count, 1)

    def test_native_rpc_matches_response_id_without_accepting_notifications(self):
        # REAL_RPC, not agent.RPC: this must exercise the genuine call loop even if a
        # patch on the module attribute has leaked from another test (see REAL_RPC above).
        rpc = object.__new__(REAL_RPC)
        rpc.counter = 0
        rpc.deadline = None
        rpc.native_errors = (OSError,)
        from unittest.mock import Mock
        rpc.channel = Mock()
        rpc.channel.recv.side_effect = [json.dumps({'id': 99, 'result': 'wrong'}),
            json.dumps({'method': 'turn/completed', 'params': {'unrelated': True}}),
            json.dumps({'id': 1, 'result': {'correct': True}})]
        self.assertEqual(rpc.call('thread/read', {'threadId': self.sid}), {'correct': True})
        self.assertEqual(json.loads(rpc.channel.send.call_args.args[0])['params']['threadId'], self.sid)


class NativeBoundaryTests(unittest.TestCase):
    def test_real_claude_socket_receives_exact_session_and_next_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'sessions').mkdir()
            endpoint = root / 'peer.sock'
            sid, rid = str(uuid.uuid4()), str(uuid.uuid4())
            pid = os.getpid()
            agent.atomic_json(root / 'sessions' / (str(pid) + '.json'), {
                'sessionId': sid, 'pid': pid, 'cwd': str(root), 'messagingSocketPath': str(endpoint)})
            received = []
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
                server.bind(str(endpoint))
                server.listen(1)
                server.settimeout(3)
                def read():
                    client, _ = server.accept()
                    with client:
                        with client.makefile('r') as stream:
                            received.append(json.loads(stream.readline()))
                thread = threading.Thread(target=read)
                thread.start()
                with patch.object(agent, 'claude_home', return_value=root):
                    state = agent.send_claude(root, {'id': sid, 'pid': pid}, rid, 'Bounded contribution')
                thread.join(timeout=4)
                self.assertFalse(thread.is_alive())
            self.assertEqual(state, 'submitted-unconfirmed')
            self.assertEqual(received[0]['session_id'], sid)
            self.assertEqual(received[0]['uuid'], rid)
            self.assertEqual(received[0]['priority'], 'next')
            self.assertEqual(received[0]['message']['content'], 'Bounded contribution')
            self.assertNotIn('token', received[0])

    def test_discovery_does_not_cross_project_or_invent_live_sessions(self):
        rows = [{'sessionId': str(uuid.uuid4()), 'cwd': '/tmp/one', 'pid': 10, 'status': 'idle'},
                {'sessionId': str(uuid.uuid4()), 'cwd': '/tmp/two', 'pid': 20, 'status': 'busy'}]
        with patch.object(agent, 'command', return_value=json.dumps(rows)):
            found = agent.claude_sessions('/tmp/one')
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['pid'], 10)


class FakeCodexHome:
    """A private CODEX_HOME with a threads store and a rollout, no daemon."""

    def __init__(self, root):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        (self.home / 'sessions').mkdir()
        self.db = self.home / 'state_5.sqlite'
        import sqlite3
        with sqlite3.connect(self.db) as c:
            c.execute('CREATE TABLE threads (id TEXT, cwd TEXT, rollout_path TEXT, name TEXT, '
                      'archived INTEGER, source TEXT, thread_source TEXT, updated_at INTEGER)')
        self.root = root
        self.env = patch.dict(os.environ, {'CODEX_HOME': str(self.home)})
        self.env.start()

    def thread(self, sid, cwd=None, archived=0, name='tui', thread_source='user', updated_at=1, source='cli'):
        import sqlite3
        log = self.home / 'sessions' / (sid + '.jsonl'); log.touch()
        with sqlite3.connect(self.db) as c:
            c.execute('INSERT INTO threads VALUES (?,?,?,?,?,?,?,?)',
                      (sid, cwd or str(self.root), str(log), name, archived, source, thread_source, updated_at))
        return log

    def close(self):
        self.env.stop(); self.tmp.cleanup()


def codex_event(text, phase='final_answer'):
    payload = {'type': 'message', 'role': 'assistant',
               'content': [{'type': 'output_text', 'text': text}]}
    if phase is not None:
        payload['phase'] = phase
    return {'type': 'response_item', 'payload': payload}


class CommentaryIsNotAReplyTests(unittest.TestCase):
    """Codex streams 'commentary' before its 'final_answer'. A marker quoted in
    commentary — say, in a fenced example — must never be archived as the reply."""

    def test_commentary_carrying_a_complete_marker_pair_is_ignored(self):
        begin, end = agent.markers('r')
        text = 'Here is the protocol:\n```\n' + begin + 'NOT A FINAL REVIEW' + end + '\n```'
        self.assertEqual(agent.assistant_text(codex_event(text, 'commentary'), 'codex'), '')

    def test_final_answer_text_is_read(self):
        self.assertEqual(agent.assistant_text(codex_event('answer', 'final_answer'), 'codex'), 'answer')

    def test_an_event_without_phase_is_read_by_explicit_policy(self):
        """Older rollouts carry no phase. Only a DECLARED commentary is excluded."""
        self.assertEqual(agent.assistant_text(codex_event('answer', None), 'codex'), 'answer')


class TuiRouteTests(unittest.TestCase):
    """A Codex TUI is a store-resident thread with no daemon. Reach it with
    `codex queue --thread`, decide the route once, and never send twice."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.codex = FakeCodexHome(self.root)
        self.app = agent.Agent(self.root)
        self.sid = str(uuid.uuid4()); self.rid = str(uuid.uuid4())
        self.log = self.codex.thread(self.sid)
        self.calls = []
        self.no_daemon = patch.object(agent, 'RPC', side_effect=agent.Unavailable('no socket'))
        self.no_daemon.start()

    def tearDown(self):
        self.no_daemon.stop(); self.codex.close(); self.tmp.cleanup()

    def fake_command(self, args, cwd=None, timeout=30):
        self.calls.append(args)
        if args[:2] == ['git', '-C']:
            return str(self.root) + '\n'
        return ''

    def test_live_target_accepts_a_saved_thread_and_says_activity_is_unknown(self):
        with patch.object(agent, 'command', side_effect=self.fake_command):
            target = agent.live_target(self.root, 'codex', self.sid)
        self.assertEqual(target['reachability'], 'native-thread')
        self.assertIn('activity unknown', target['status'])

    def test_live_target_refuses_an_archived_thread(self):
        dead = str(uuid.uuid4()); self.codex.thread(dead, archived=1)
        with patch.object(agent, 'command', side_effect=self.fake_command):
            with self.assertRaises(agent.Unavailable):
                agent.live_target(self.root, 'codex', dead)

    def test_live_target_refuses_a_thread_from_another_project(self):
        other = str(uuid.uuid4()); self.codex.thread(other, cwd='/tmp')
        with patch.object(agent, 'command', side_effect=self.fake_command):
            with self.assertRaises(agent.Unavailable):
                agent.live_target(self.root, 'codex', other)

    def test_ask_sends_once_via_codex_queue_with_cd_before_the_subcommand(self):
        with patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
        sends = [a for a in self.calls if a[:1] == ['codex']]
        self.assertEqual(len(sends), 1, 'exactly one enqueue')
        args = sends[0]
        self.assertEqual(args[:2], ['codex', 'queue'])
        self.assertEqual(args[args.index('--cd') + 1], str(self.root))
        self.assertEqual(args[args.index('--thread') + 1], self.sid)
        self.assertIn('--message', args)
        self.assertIn(agent.markers(self.rid)[0], args[args.index('--message') + 1])
        self.assertEqual(record['status'], 'submitted-unconfirmed')
        self.assertEqual(record.get('route'), 'codex-queue')

    def test_uncertain_enqueue_is_retained_and_never_resent(self):
        def flaky(args, cwd=None, timeout=30):
            self.calls.append(args)
            if args[:1] == ['codex']:
                raise subprocess.TimeoutExpired(args, timeout)
            return self.fake_command(args, cwd, timeout)
        with patch.object(agent, 'command', side_effect=flaky):
            first = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
            second = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
        self.assertIn('error', first)
        self.assertNotIn('Review it.', first['error'], 'a timeout must not retain the prompt')
        self.assertNotIn(str(self.root), first['error'], 'nor the project path')
        self.assertEqual(first['status'], 'delivery-uncertain')
        self.assertEqual(second['request_id'], first['request_id'])
        self.assertEqual(sum(1 for a in self.calls if a[:1] == ['codex']), 1)

    def test_reply_is_read_from_the_tui_rollout_by_markers(self):
        with patch.object(agent, 'command', side_effect=self.fake_command):
            self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
            begin, end = agent.markers(self.rid)
            with self.log.open('a') as f:
                f.write(json.dumps(codex_event('thinking about ' + begin, 'commentary')) + '\n')
                f.write(json.dumps(codex_event(begin + 'Finding: keep it.' + end)) + '\n')
            record = self.app.status(self.rid)
        self.assertEqual(record['status'], 'reply-received')
        self.assertEqual(record['reply'], 'Finding: keep it.')

    def test_discovery_lists_saved_threads_without_the_daemon_or_websockets(self):
        other = str(uuid.uuid4()); self.codex.thread(other, cwd='/tmp')
        dead = str(uuid.uuid4()); self.codex.thread(dead, archived=1)
        spawned = str(uuid.uuid4()); self.codex.thread(spawned, thread_source='subagent')
        with patch.object(agent, 'command', side_effect=self.fake_command):
            listing = self.app.list()
        ids = {row['id'] for row in listing['sessions'] if row['provider'] == 'codex'}
        self.assertEqual(ids, {self.sid})
        row = next(r for r in listing['sessions'] if r['id'] == self.sid)
        self.assertEqual(row['reachability'], 'native-thread')

    def test_two_interleaved_requests_each_receive_only_their_own_reply(self):
        """Two requests in flight on one thread, answered out of order: each
        request reads from its own offset and matches only its own markers."""
        second = str(uuid.uuid4())
        with patch.object(agent, 'command', side_effect=self.fake_command):
            self.app.ask('codex', self.sid, 'First question.', 'Reviewer', self.rid)
            self.app.ask('codex', self.sid, 'Second question.', 'Reviewer', second)
            b1, e1 = agent.markers(self.rid); b2, e2 = agent.markers(second)
            with self.log.open('a') as f:
                f.write(json.dumps(codex_event(b2 + 'answer two' + e2)) + '\n')
                f.write(json.dumps(codex_event(b1 + 'answer one' + e1)) + '\n')
            one, two = self.app.status(self.rid), self.app.status(second)
        self.assertEqual((one['status'], one['reply']), ('reply-received', 'answer one'))
        self.assertEqual((two['status'], two['reply']), ('reply-received', 'answer two'))


class OneRouteOneSendTests(TuiRouteTests):
    """With a daemon present, the app-server route is taken — and the CLI route
    must not fire, whether the daemon send succeeded or went uncertain."""

    def setUp(self):
        super().setUp()
        self.no_daemon.stop()  # this class supplies its own daemon behaviour
        sock = self.codex.home / 'app-server-control'; sock.mkdir()
        (sock / 'app-server-control.sock').touch()  # existence is all daemon_socket() checks

    def tearDown(self):
        self.no_daemon.start()  # so the parent tearDown can stop it
        super().tearDown()

    def rpc(self, *responses):
        from unittest.mock import MagicMock
        rpc = MagicMock(); rpc.__enter__.return_value = rpc
        rpc.call.side_effect = list(responses)
        return patch.object(agent, 'RPC', return_value=rpc)

    def test_daemon_success_means_no_cli_enqueue(self):
        loaded = {'thread': {'cwd': str(self.root), 'status': {'type': 'active'}}}
        with self.rpc(loaded, loaded, {'queuedSubmission': {'id': 'q1'}}), \
             patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
        self.assertEqual((record['status'], record['route']), ('queued', 'app-server'))
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [], 'CLI must not fire')

    def test_daemon_uncertainty_mid_send_never_falls_back_to_cli(self):
        loaded = {'thread': {'cwd': str(self.root), 'status': {'type': 'active'}}}
        with self.rpc(loaded, loaded, agent.Unavailable('Native RPC timed out; delivery may be uncertain')), \
             patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
        self.assertEqual(record['status'], 'delivery-uncertain')
        self.assertIn('uncertain', record.get('error', ''))
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [], 'no second send on another route')


class OpusReviewTests(TuiRouteTests):
    """Findings from the cross-model review of the TUI route, each pinned."""

    def test_F1_unowned_app_server_thread_the_daemon_reports_offline_is_refused_not_queued(self):
        """For an app-server-created thread (source='vscode'), notLoaded and not
        ours means the owner's session is offline: refuse, never `codex queue` it.
        (A TUI is different — see the final-review tests — the daemon reports
        every TUI as notLoaded because it never loads them.)"""
        import sqlite3
        with sqlite3.connect(self.codex.db) as c:
            c.execute("UPDATE threads SET source='vscode', thread_source=NULL WHERE id=?", (self.sid,))
        self.no_daemon.stop()
        sock = self.codex.home / 'app-server-control'; sock.mkdir(exist_ok=True)
        (sock / 'app-server-control.sock').touch()
        from unittest.mock import MagicMock
        rpc = MagicMock(); rpc.__enter__.return_value = rpc
        offline = {'thread': {'cwd': str(self.root), 'status': {'type': 'notLoaded'}}}
        rpc.call.side_effect = [offline, offline]
        try:
            with patch.object(agent, 'RPC', return_value=rpc), \
                 patch.object(agent, 'command', side_effect=self.fake_command):
                record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
        finally:
            self.no_daemon.start()
        self.assertEqual(record['status'], 'delivery-uncertain')
        self.assertIn('offline', record.get('error', ''))
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [], 'no enqueue to an offline unowned thread')

    def test_F1b_a_dormant_owned_app_server_partner_is_resumed_through_rpc_not_codex_queue(self):
        """Kerd's own app-server threads are `vscode` with no thread_source in the
        real store, so accepting `vscode/user` app threads leaves them on the RPC route."""
        import sqlite3
        with sqlite3.connect(self.codex.db) as c:
            c.execute("UPDATE threads SET source='vscode', thread_source=NULL WHERE id=?", (self.sid,))
        self.no_daemon.stop()
        sock = self.codex.home / 'app-server-control'; sock.mkdir(exist_ok=True)
        (sock / 'app-server-control.sock').touch()
        from unittest.mock import MagicMock
        rpc = MagicMock(); rpc.__enter__.return_value = rpc
        dormant = {'thread': {'cwd': str(self.root), 'status': {'type': 'notLoaded'}}}
        rpc.call.side_effect = [dormant, {}, {'queuedSubmission': {'id': 'q1'}}]
        record = {}
        try:
            with patch.object(agent, 'RPC', return_value=rpc), \
                 patch.object(agent, 'command', side_effect=self.fake_command):
                self.app.send_codex(self.sid, 'Review it.', self.rid, record, owned_partner=True)
        finally:
            self.no_daemon.start()
        self.assertEqual([c.args[0] for c in rpc.call.call_args_list],
                         ['thread/read', 'thread/resume', 'thread/queue/add'])
        self.assertEqual(record['route'], 'app-server')
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [], 'never codex queue for an owned partner')

    def test_F2_a_moved_rollout_reports_observation_unavailable_without_a_path(self):
        with patch.object(agent, 'command', side_effect=self.fake_command):
            self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
            self.log.rename(self.log.with_suffix('.archived'))
            record = self.app.status(self.rid)
        self.assertEqual(record['status'], 'observation-unavailable')
        # The path stays in the private record; it must not ride the error text
        # that the CLI prints.
        self.assertNotIn(str(self.codex.home), record['error'])

    def test_F3_only_final_answer_or_unphased_text_counts(self):
        for phase in ('analysis', 'reasoning', 'commentary'):
            self.assertEqual(agent.assistant_text(codex_event('X', phase), 'codex'), '', phase)
        self.assertEqual(agent.assistant_text(codex_event('X', 'final_answer'), 'codex'), 'X')
        self.assertEqual(agent.assistant_text(codex_event('X', None), 'codex'), 'X')

    def test_F4_exec_runs_are_not_listed_and_hidden_threads_cannot_be_selected(self):
        import sqlite3
        exec_run = str(uuid.uuid4()); self.codex.thread(exec_run)
        spawned = str(uuid.uuid4()); self.codex.thread(spawned, thread_source='subagent')
        with sqlite3.connect(self.codex.db) as c:
            c.execute("UPDATE threads SET source='exec' WHERE id=?", (exec_run,))
        with patch.object(agent, 'command', side_effect=self.fake_command):
            listed = {r['id'] for r in self.app.list()['sessions'] if r['provider'] == 'codex'}
            self.assertEqual(listed, {self.sid})
            for hidden in (exec_run, spawned):
                with self.assertRaises(agent.Unavailable):
                    agent.live_target(self.root, 'codex', hidden)
                with self.assertRaises(agent.Unavailable):
                    agent.stored_thread(self.root, hidden)

    def test_F4b_a_codex_app_thread_a_person_opened_is_listed_selectable_and_queued(self):
        app_thread = str(uuid.uuid4()); self.codex.thread(app_thread, source='vscode')
        app_made = str(uuid.uuid4()); self.codex.thread(app_made, source='vscode', thread_source=None)
        with patch.object(agent, 'command', side_effect=self.fake_command):
            listed = {r['id'] for r in self.app.list()['sessions'] if r['provider'] == 'codex'}
            self.assertEqual(listed, {self.sid, app_thread})
            self.assertEqual(agent.stored_thread(self.root, app_thread)['id'], app_thread)
            with self.assertRaises(agent.Unavailable):
                agent.stored_thread(self.root, app_made)
            self.app.ask('codex', app_thread, 'Review it.', 'Reviewer', self.rid)
        args = next(a for a in self.calls if a[:1] == ['codex'])
        self.assertEqual(args[:2], ['codex', 'queue'])
        self.assertIn(app_thread, args)

    def test_F5_cd_follows_the_queue_subcommand(self):
        with patch.object(agent, 'command', side_effect=self.fake_command):
            self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
        args = next(a for a in self.calls if a[:1] == ['codex'])
        self.assertEqual(args[1], 'queue')
        self.assertEqual(args[args.index('--cd') + 1], str(self.root))
        self.assertGreater(args.index('--cd'), args.index('queue'))

    def test_F7_an_owned_partner_whose_store_row_moved_project_is_not_sent(self):
        import sqlite3
        with sqlite3.connect(self.codex.db) as c:
            c.execute("UPDATE threads SET cwd='/tmp' WHERE id=?", (self.sid,))
        # fresh=True skips transcript(), so the pre-send stored_thread() check
        # in send_codex is the only project guard on this path — the one the
        # review's mutation deleted without a test noticing.
        with patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid,
                                  fresh=True, owned_partner=True)
        self.assertEqual(record['status'], 'delivery-uncertain')
        self.assertIn('another project', record.get('error', ''))
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [])

    def test_followup_one_unresolvable_cwd_does_not_hide_later_threads(self):
        later = str(uuid.uuid4()); self.codex.thread(later)
        ghost = str(uuid.uuid4()); self.codex.thread(ghost, cwd=str(self.root / 'gone'), updated_at=9)  # newest: scanned first
        def cmd(args, cwd=None, timeout=30):
            if args[:2] == ['git', '-C'] and 'gone' in args[2]:
                raise agent.Unavailable('not a git repository')
            return self.fake_command(args, cwd, timeout)
        with patch.object(agent, 'command', side_effect=cmd):
            listed = {r['id'] for r in self.app.list()['sessions'] if r['provider'] == 'codex'}
        self.assertEqual(listed, {self.sid, later})


class ReleaseFollowupTests(unittest.TestCase):
    setUp = QueueTests.setUp
    tearDown = QueueTests.tearDown
    send = QueueTests.send
    ask = QueueTests.ask

    def append_event(self, provider, text, mid):
        if provider == 'claude':
            event = {'type': 'assistant', 'message': {'id': mid,
                     'content': [{'type': 'text', 'text': text}]}}
        else:
            event = {'type': 'response_item', 'payload': {'id': mid,
                     'type': 'message', 'role': 'assistant', 'phase': 'final_answer',
                     'content': [{'type': 'output_text', 'text': text}]}}
        with self.log.open('a') as stream:
            stream.write(json.dumps(event) + '\n')

    def test_marker_mention_then_update_never_freezes_a_false_reply(self):
        for provider in ('claude', 'codex'):
            for poll_between in (False, True):
                for suffix in ('', ' after reading.'):
                    with self.subTest(provider=provider, poll=poll_between, suffix=suffix):
                        rid = str(uuid.uuid4())
                        self.app.new_request(provider, self.sid, 'Review', 'Reviewer', rid, self.log)
                        begin, end = agent.markers(rid)
                        self.append_event(provider, f'I will use {begin} and {end}' + suffix, 'mention')
                        if poll_between:
                            self.assertNotIn('reply', self.app.status(rid))
                        self.append_event(provider, 'Still reviewing.', 'update')
                        self.assertNotIn('reply', self.app.status(rid))
                        self.append_event(provider, begin + '\nThe complete finding.\n' + end, 'answer')
                        self.assertEqual(self.app.status(rid)['reply'], 'The complete finding.')

    def test_valid_opening_split_across_events_is_still_retrieved(self):
        for provider in ('claude', 'codex'):
            with self.subTest(provider=provider):
                rid = str(uuid.uuid4())
                self.app.new_request(provider, self.sid, 'Review', 'Reviewer', rid, self.log)
                begin, end = agent.markers(rid)
                self.append_event(provider, begin[:12], 'answer')
                self.assertNotIn('reply', self.app.status(rid))
                self.append_event(provider, begin[12:] + '\nFinding with ', 'answer')
                self.append_event(provider, 'its qualification.\n' + end, 'answer')
                self.assertEqual(self.app.status(rid)['reply'], 'Finding with its qualification.')

    def test_oversize_preflight_uses_serialized_frame_before_recording(self):
        # Escaping makes this exceed the cap even though the raw text fits.
        with patch.object(agent, 'FRAME_LIMIT', 2000), patch('socket.socket') as socket_call:
            with self.assertRaisesRegex(agent.Unavailable, 'frame limit'):
                self.ask('\U0001f600' * 200)
            self.assertFalse(list((self.app.state / 'requests').glob('*.json')))
            self.assertEqual(self.sent, [])
            socket_call.assert_not_called()

    def test_prepared_frame_is_exact_and_retry_does_not_send_again(self):
        with patch.object(agent, 'send_claude', return_value='submitted-unconfirmed') as send:
            result = self.ask('Read café and "quotes".\nNo edits.')
            frame = send.call_args.kwargs['frame']
            decoded = json.loads(frame)
            self.assertEqual(decoded['session_id'], self.sid)
            self.assertEqual(decoded['uuid'], self.rid)
            self.assertEqual(decoded['message']['content'], send.call_args.args[3])
            with patch.object(agent, 'FRAME_LIMIT', 1):
                self.assertEqual(self.ask('Read café and "quotes".\nNo edits.'), result)
            self.assertEqual(send.call_count, 1)

    def test_attempted_claude_timeout_stays_recorded_without_resend(self):
        timeout = subprocess.TimeoutExpired(['claude', 'private-prompt'], 5)
        with patch.object(agent, 'send_claude', side_effect=timeout) as send:
            record = self.ask()
            self.assertEqual(record['status'], 'delivery-uncertain')
            self.assertIn('timed out', record['error'])
            self.assertNotIn('private-prompt', record['error'])
            self.assertEqual(self.ask(), record)
            self.assertEqual(send.call_count, 1)


class FableFoundationTests(QueueTests):
    """Findings from the cross-model review of the committed foundation."""

    def test_1_a_prose_mention_of_both_markers_is_not_a_reply(self):
        self.ask()
        begin, end = agent.markers(self.rid)
        self.append(f'Understood. I will put the answer between {begin} and {end} once I have read the files.')
        self.assertNotEqual(self.app.status(self.rid)['status'], 'reply-received')
        self.answer('The real answer.')
        self.assertEqual(self.app.status(self.rid)['reply'], 'The real answer.')

    def test_1_the_framed_prompt_never_places_the_markers_adjacent(self):
        text = agent.framed_prompt(self.root, self.rid, 'Reviewer', 'Do it.')
        begin, end = agent.markers(self.rid)
        between = text[text.index(begin) + len(begin):text.index(end)]
        self.assertGreater(len(between.strip()), 20, 'markers adjacent in the prompt invite an echo that parses as a reply')

    def test_3_owned_and_main_report_no_private_path(self):
        missing = self.root / 'nowhere' / 'x.sock'
        with self.assertRaises((agent.Unavailable, OSError)) as caught:
            agent.owned(missing, stat.S_ISREG)
        self.assertNotIn(str(self.root), str(caught.exception))
        import io, contextlib
        err = io.StringIO()
        with contextlib.redirect_stderr(err), patch.object(sys, 'argv',
                ['agent.py', '--project', str(self.root), 'ask', '--alias', 'nobody',
                 '--prompt-file', '/dev/null', '--role', 'r']):
            self.assertEqual(agent.main(), 2)
        self.assertNotIn(str(self.root), err.getvalue())
        self.assertIn('nobody', err.getvalue())

    def test_5_an_oversized_frame_is_refused_before_any_record_is_written(self):
        huge = 'x' * 1_100_000
        for item in self.patches: item.stop()  # the real send_claude, not the fixture's mock
        try:
            with self.assertRaises(agent.Unavailable) as caught:
                agent.send_claude(self.root, self.target, self.rid, huge)
        finally:
            for item in self.patches: item.start()
        self.assertIn('frame limit', str(caught.exception))
        self.assertFalse(list((self.app.state / 'requests').glob('*.json')) if (self.app.state / 'requests').exists() else [])

    def test_identity_recheck_before_socket_write_binds(self):
        """Mutation gap from the review: dropping send_claude's identity re-check
        was not caught. This pins it."""
        for item in self.patches: item.stop()
        meta = agent.claude_home() / 'sessions' / f"{self.target['pid']}.json"
        written = []
        try:
            with patch.object(agent, 'claude_home', return_value=self.root), \
                 patch.object(agent, 'read_json', return_value={'sessionId': 'someone-else',
                              'pid': self.target['pid'], 'cwd': str(self.root),
                              'messagingSocketPath': 'uds:/nonexistent'}), \
                 patch('socket.socket', side_effect=lambda *a, **k: written.append(1)):
                with self.assertRaises(agent.Unavailable) as caught:
                    agent.send_claude(self.root, self.target, self.rid, 'hello')
        finally:
            for item in self.patches: item.start()
        self.assertIn('identity', str(caught.exception))
        self.assertEqual(written, [], 'no socket opened after an identity mismatch')

    def test_followup_one_bad_claude_row_does_not_abort_the_listing(self):
        rows = [{'sessionId': 'not-a-uuid', 'cwd': str(self.root), 'pid': 1},
                {'sessionId': self.sid, 'cwd': str(self.root), 'pid': 2, 'status': 'idle'}]
        for item in self.patches: item.stop()
        try:
            with patch.object(agent, 'command', return_value=json.dumps(rows)):
                found = agent.claude_sessions(self.root)
        finally:
            for item in self.patches: item.start()
        self.assertEqual([r['id'] for r in found], [self.sid])

    def test_followup_a_changed_daemon_page_shape_does_not_lose_claude_rows(self):
        from unittest.mock import MagicMock
        rpc = MagicMock(); rpc.__enter__.return_value = rpc
        rpc.call.side_effect = [{'unexpected': 'shape'}]
        for item in self.patches: item.stop()
        try:
            with patch.object(agent, 'RPC', return_value=rpc), \
                 patch.object(agent, 'claude_sessions', return_value=[{'provider': 'claude', 'id': self.sid,
                              'name': 'me', 'cwd': str(self.root), 'pid': 1, 'status': 'idle',
                              'reachability': 'native-listed', 'kind': 'interactive'}]):
                listing = self.app.list()
        finally:
            for item in self.patches: item.start()
        self.assertEqual([r['id'] for r in listing['sessions'] if r['provider'] == 'claude'], [self.sid])
        self.assertIn('codex', listing['unavailable'])


class FinalReviewTests(TuiRouteTests):
    """Findings from the final cross-model pass over the whole diff."""

    def setUp(self):
        super().setUp()
        self.no_daemon_suspended = False

    def daemon(self, *responses):
        """A daemon that knows the thread but never loads it — how every TUI looks."""
        from unittest.mock import MagicMock
        self.no_daemon.stop()
        self.no_daemon_suspended = True
        sock = self.codex.home / 'app-server-control'; sock.mkdir(exist_ok=True)
        (sock / 'app-server-control.sock').touch()
        rpc = MagicMock(); rpc.__enter__.return_value = rpc
        rpc.call.side_effect = list(responses)
        return patch.object(agent, 'RPC', return_value=rpc)

    def tearDown(self):
        # Restart only what daemon() actually stopped. Starting an already-started
        # patcher re-saves the current value — by then a MagicMock — as its original,
        # so the parent's single stop() restores the mock and agent.RPC stays patched
        # for every later test. Python raises "Patch is already started" from 3.12.8,
        # but CI's 3.12.3 has no such guard and the double start silently succeeds;
        # `is_started` cannot carry this state because it does not exist there either.
        if self.no_daemon_suspended:
            self.no_daemon.start()
            self.no_daemon_suspended = False
        super().tearDown()

    def test_1_a_tui_takes_codex_queue_even_when_a_daemon_reports_it_not_loaded(self):
        offline = {'thread': {'cwd': str(self.root), 'status': {'type': 'notLoaded'}}}
        with self.daemon(offline, offline), patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
        self.assertEqual((record['status'], record['route']), ('submitted-unconfirmed', 'codex-queue'))
        self.assertEqual(sum(1 for a in self.calls if a[:1] == ['codex']), 1)

    def test_4_an_owned_app_server_partner_with_no_daemon_is_told_the_server_is_down(self):
        import sqlite3
        with sqlite3.connect(self.codex.db) as c:
            c.execute("UPDATE threads SET source='vscode', thread_source=NULL WHERE id=?", (self.sid,))
        with patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid,
                                  fresh=True, owned_partner=True)
        self.assertEqual(record['status'], 'delivery-uncertain')
        self.assertIn('not running', record['error'])
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [])

    def test_2_a_block_ending_in_a_prose_mention_is_not_a_reply(self):
        with patch.object(agent, 'command', side_effect=self.fake_command):
            self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid)
            begin, end = agent.markers(self.rid)
            with self.log.open('a') as f:
                f.write(json.dumps(codex_event(f"Sure. I'll place the answer between {begin} and {end}")) + '\n')
            self.assertNotEqual(self.app.status(self.rid)['status'], 'reply-received')
            with self.log.open('a') as f:
                f.write(json.dumps(codex_event(f"{begin}\nThe real answer.\n{end}")) + '\n')
            self.assertEqual(self.app.status(self.rid)['reply'], 'The real answer.')

    def test_5_the_full_window_note_survives_a_daemon_note(self):
        import sqlite3
        with sqlite3.connect(self.codex.db) as c:
            for i in range(200):
                c.execute('INSERT INTO threads VALUES (?,?,?,?,?,?,?,?)',
                          (str(uuid.uuid4()), '/tmp', '', None, 0, 'cli', 'user', 5))
        notes = {}
        with patch.object(agent, 'command', side_effect=self.fake_command):
            agent.codex_sessions(self.root, notes)
        self.assertIn('window', notes['codex'])
        self.assertIn('Partial discovery', notes['codex'])

    def test_an_owned_tui_is_never_resumed_through_the_daemon(self):
        """Even when this adapter owns the alias, a session a person opened is
        queued to as it stands; the daemon must not resume it."""
        offline = {'thread': {'cwd': str(self.root), 'status': {'type': 'notLoaded'}}}
        with self.daemon(offline, offline) as rpc_ctor, patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid,
                                  fresh=True, owned_partner=True)
        rpc = rpc_ctor.return_value
        self.assertEqual(record['route'], 'codex-queue')
        self.assertNotIn('thread/resume', [c.args[0] for c in rpc.call.call_args_list])
        self.assertEqual(sum(1 for a in self.calls if a[:1] == ['codex']), 1)


class LaunchWindowTests(unittest.TestCase):
    """The launch short id is persisted before the listing wait, and the wait is 15 s."""

    def test_7_short_id_is_persisted_and_the_wait_is_fifteen_seconds(self):
        import time as _time
        tmp = tempfile.TemporaryDirectory(); root = Path(tmp.name).resolve()
        subprocess.run(['git', 'init', '-q', str(root)], check=True)
        app = agent.Agent(root)
        prompt = root / 'p.md'; prompt.write_text('Do it.')
        launched = []
        clock = {'t': 0.0}
        fake_time = type('T', (), {'monotonic': staticmethod(lambda: clock['t']),
                                   'sleep': staticmethod(lambda s: clock.__setitem__('t', clock['t'] + 1.0)),
                                   'time': staticmethod(_time.time)})
        def cmd(args, cwd=None, timeout=30):
            if args[:2] == ['git', '-C']:
                return str(root) + '\n'
            if args[:1] == ['claude'] and '--bg' in args:
                launched.append(args)
                return 'backgrounded · abcdef12\n'
            return '[]'
        try:
            with patch.object(agent, 'command', side_effect=cmd), \
                 patch.object(agent, 'claude_sessions', return_value=[]), \
                 patch.object(agent, 'time', fake_time):
                with self.assertRaises(agent.Unavailable) as caught:
                    app.start('claude', 'partner', 'slow', str(prompt), 'Reviewer')
                with self.assertRaises(agent.Unavailable):
                    app.start('claude', 'partner', 'editor', str(prompt), 'Builder', writable=True)
            rules = [args[args.index('--allowedTools') + 1] for args in launched]
            self.assertEqual(rules, ['Read,Glob,Grep', 'Read,Glob,Grep,Edit(./**),Write(./**)'],
                             'an editor may write inside its own folder only')
            self.assertIn('abcdef12', str(caught.exception))
            self.assertGreaterEqual(clock['t'], 15.0, 'the wait must run the full window')
            saved = json.loads((app.state / 'partners' / 'slow.json').read_text())
            self.assertEqual(saved.get('native_short_id'), 'abcdef12')
        finally:
            tmp.cleanup()


class SymlinkedDaemonSocketTests(unittest.TestCase):
    """codex-cli 0.167.2 makes the control socket a symlink into
    /private/tmp/codex-daemon-<uid>/ (seen 2026-11-12). It is followed one level,
    only to this account's socket in a folder this account owns with no group or
    other bits, and the connection goes to the checked target."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir='/tmp')  # short: AF_UNIX paths are capped
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.home = base / 'c'
        self.control = self.home / 'app-server-control'
        self.control.mkdir(parents=True, mode=0o700)
        self.daemon = base / 'd'
        self.daemon.mkdir(mode=0o700)
        self.target = self.daemon / 's'
        self.listener = self.bind(self.target)
        self.link = self.control / 'app-server-control.sock'
        self.link.symlink_to(self.target)
        env = patch.dict(os.environ, {'CODEX_HOME': str(self.home)})
        env.start()
        self.addCleanup(env.stop)

    def bind(self, path):
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        listener.bind(str(path))
        listener.listen(4)
        self.addCleanup(listener.close)
        return listener

    def connect_attempt(self, on_connect=None, during=None, uid=None):
        """Construct the real RPC against a stand-in websockets module and
        return the path its socket connected to (None if it never connected)
        and its refusal (None if it connected). `during` runs after the
        connect and before the checks, as a racing replacement would; `uid`
        stands in for the peer's account. self.handshakes lists each
        websockets handshake begun: the first bytes anything sends."""
        import types
        from unittest.mock import MagicMock
        tried, self.handshakes = [], []
        self.channel = MagicMock()
        self.channel.recv.return_value = json.dumps({'id': 1, 'result': {}})
        def unix_connect(path=None, sock=None, **kwargs):
            self.assertIsNone(path, 'websockets must be handed the checked socket, not a path')
            self.handshakes.append(sock)
            if on_connect is None:
                raise OSError('stand-in: no websocket here')
            on_connect()
            return self.channel
        real_peer_uid = agent.socket_peer_uid
        def peer(channel, platform=None):
            tried.append(channel.getpeername())
            if during:
                during()
            return real_peer_uid(channel, platform) if uid is None else uid
        client = types.ModuleType('websockets.sync.client'); client.unix_connect = unix_connect
        exceptions = types.ModuleType('websockets.exceptions')
        exceptions.WebSocketException = type('WebSocketException', (Exception,), {})
        modules = {'websockets': types.ModuleType('websockets'),
                   'websockets.sync': types.ModuleType('websockets.sync'),
                   'websockets.sync.client': client, 'websockets.exceptions': exceptions}
        with patch.dict(sys.modules, modules), patch.object(agent, 'socket_peer_uid', side_effect=peer):
            try:
                REAL_RPC(self.home).close()
            except agent.Unavailable as exc:
                return (tried[0] if tried else None), str(exc)
        return (tried[0] if tried else None), None

    def test_a_link_to_own_socket_in_a_private_folder_is_followed_and_connected_to(self):
        self.assertEqual(agent.owned_socket(agent.daemon_socket())[0], self.target)
        tried, error = self.connect_attempt()
        self.assertEqual(tried, str(self.target))
        self.assertIn('connection failed', error)

    def test_a_relative_link_resolves_against_its_own_folder(self):
        self.link.unlink()
        self.link.symlink_to(os.path.relpath(self.target, self.control))
        self.assertEqual(agent.owned_socket(self.link)[0], self.target)

    def test_a_plain_socket_is_unchanged(self):
        self.link.unlink()
        self.bind(self.link)
        self.assertEqual(agent.owned_socket(self.link)[0], self.link)
        self.assertEqual(self.connect_attempt()[0], str(self.link))

    def test_a_dangling_link_is_refused(self):
        self.listener.close(); self.target.unlink()
        with self.assertRaises(agent.Unavailable):
            agent.owned_socket(self.link)
        tried, error = self.connect_attempt()
        self.assertIsNone(tried)
        self.assertIn('not running', error)

    def test_a_folder_open_to_group_or_other_is_refused(self):
        for mode in (0o750, 0o705, 0o770):
            self.daemon.chmod(mode)
            with self.assertRaisesRegex(agent.Unavailable, 'other accounts'):
                agent.owned_socket(self.link)
            self.assertIsNone(self.connect_attempt()[0])
        self.daemon.chmod(0o700)

    def test_a_socket_or_folder_owned_by_another_account_is_refused(self):
        actual = Path.lstat
        for foreign in (self.target, self.daemon, self.link):
            def lstat(path, *args, **kwargs):
                info = actual(path, *args, **kwargs)
                if Path(path) == foreign:
                    fields = list(info[:10]); fields[4] = info.st_uid + 1
                    return os.stat_result(fields)
                return info
            with patch.object(Path, 'lstat', autospec=True, side_effect=lstat):
                with self.assertRaises(agent.Unavailable, msg=str(foreign)):
                    agent.owned_socket(self.link)
                self.assertIsNone(self.connect_attempt()[0], str(foreign))

    def test_a_non_socket_target_is_refused(self):
        regular = self.daemon / 'f'; regular.write_text('not a socket')
        self.link.unlink(); self.link.symlink_to(regular)
        with self.assertRaises(agent.Unavailable):
            agent.owned_socket(self.link)
        self.assertIsNone(self.connect_attempt()[0])

    def test_a_chain_of_links_is_not_walked(self):
        hop = self.daemon / 'hop'; hop.symlink_to(self.target)
        self.link.unlink(); self.link.symlink_to(hop)
        with self.assertRaises(agent.Unavailable):
            agent.owned_socket(self.link)


    # Review r1 (2026-11-12): the folders above the target, and a replacement
    # racing the connect.
    def relink(self, target):
        self.link.unlink(); self.link.symlink_to(target)

    def nested(self, mode, name='a'):
        """A socket two folders down, under an ancestor with `mode` (the owner
        keeps rwx in every mode used, so the temporary folder still cleans up)."""
        middle = self.daemon.parent / name; middle.mkdir()
        inner = middle / 'd'; inner.mkdir(mode=0o700)
        self.bind(inner / 's')
        middle.chmod(mode)
        self.relink(inner / 's')
        return inner / 's'

    def test_an_ancestor_others_can_write_without_sticky_is_refused(self):
        for mode in (0o770, 0o707, 0o777):
            with self.subTest(mode=oct(mode)):
                self.nested(mode, name=oct(mode))
                with self.assertRaisesRegex(agent.Unavailable, 'other accounts can change'):
                    agent.owned_socket(self.link)
                self.assertIsNone(self.connect_attempt()[0])

    def test_a_sticky_world_writable_ancestor_is_accepted(self):
        target = self.nested(0o1777)
        self.assertEqual(agent.owned_socket(self.link)[0], target)
        self.assertEqual(self.connect_attempt(lambda: None), (str(target), None))

    def test_an_ancestor_owned_by_another_account_is_refused(self):
        actual = Path.lstat
        def lstat(path, *args, **kwargs):
            info = actual(path, *args, **kwargs)
            if Path(path) == self.daemon.parent:
                fields = list(info[:10]); fields[4] = os.getuid() + 1
                return os.stat_result(fields)
            return info
        with patch.object(Path, 'lstat', autospec=True, side_effect=lstat):
            with self.assertRaisesRegex(agent.Unavailable, 'other accounts can change'):
                agent.owned_socket(self.link)

    def test_a_symlinked_ancestor_is_refused(self):
        real = self.daemon.parent / 'real'; real.mkdir(mode=0o700)
        inner = real / 'd'; inner.mkdir(mode=0o700); self.bind(inner / 's')
        alias = self.daemon.parent / 'alias'; alias.symlink_to(real)
        self.relink(alias / 'd' / 's')
        with self.assertRaisesRegex(agent.Unavailable, 'other accounts can change'):
            agent.owned_socket(self.link)
        self.assertIsNone(self.connect_attempt()[0])

    def test_a_dotdot_link_is_checked_and_connected_as_the_normalized_path(self):
        self.relink(os.path.relpath(self.target, self.control))  # ../../d/s
        target, _ = agent.owned_socket(self.link)
        self.assertNotIn('..', str(target))
        self.assertEqual(self.connect_attempt()[0], str(self.target))

    def test_an_unchanged_socket_connects(self):
        self.assertEqual(self.connect_attempt(lambda: None), (str(self.target), None))

    def swap_socket(self, path):
        def swap():
            path.unlink(); self.bind(path)  # same name, new inode
        return swap

    def swap_folder(self):
        def swap():
            # The socket keeps its inode (a rename); only the folder is new.
            old = self.daemon.with_name('old'); self.daemon.rename(old)
            self.daemon.mkdir(mode=0o700); (old / 's').rename(self.target)
        return swap

    def test_a_socket_or_folder_replaced_during_the_connect_is_refused(self):
        for name, swap in (('socket', self.swap_socket(self.target)), ('folder', self.swap_folder())):
            with self.subTest(name):
                tried, error = self.connect_attempt(during=swap)
                self.assertEqual(tried, str(self.target))
                self.assertIn('changed while connecting', error or '')
                self.assertEqual(self.handshakes, [], 'nothing sent')

    def test_a_plain_socket_replaced_during_the_connect_is_refused(self):
        self.link.unlink(); self.bind(self.link)
        tried, error = self.connect_attempt(during=self.swap_socket(self.link))
        self.assertEqual(tried, str(self.link))
        self.assertIn('changed while connecting', error or '')
        self.assertEqual(self.handshakes, [])

    # Review r2 (2026-11-12): mode bits miss macOS ACLs, so the listener's
    # account is read from the connection itself, before anything is sent.
    def test_a_listener_of_this_account_is_accepted_on_either_path(self):
        self.assertEqual(self.connect_attempt(lambda: None), (str(self.target), None))
        self.assertEqual(len(self.handshakes), 1)
        self.link.unlink(); self.bind(self.link)
        self.assertEqual(self.connect_attempt(lambda: None), (str(self.link), None))

    def test_a_listener_of_another_account_is_refused_before_anything_is_sent(self):
        for name in ('link', 'plain'):
            with self.subTest(name):
                if name == 'plain':
                    self.link.unlink(); self.listener = self.bind(self.link)
                tried, error = self.connect_attempt(lambda: None, uid=os.getuid() + 1)
                self.assertIsNotNone(tried)
                self.assertEqual(error, 'Codex native socket is served by another account; not used')
                self.assertEqual(self.handshakes, [], 'no handshake begun')
                connection, _ = self.listener.accept()
                with connection:
                    connection.settimeout(2)
                    self.assertEqual(connection.recv(1), b'', 'closed with no byte sent')

    def test_an_unreadable_peer_is_refused_before_anything_is_sent(self):
        def unreadable(channel, platform=None):
            raise agent.Unavailable('Socket peer could not be identified')
        with patch.object(agent, 'socket_peer_uid', side_effect=unreadable):
            self.assertIn('could not be identified', self.connect_attempt(lambda: None)[1])
        self.assertEqual(self.handshakes, [])


class PeerCredentialTests(unittest.TestCase):
    """The peer-credential struct is parsed in one place, and every odd reading
    is a refusal: the Codex socket is used only when its listener is this account's."""

    def xucred(self, uid, version=0):
        return struct.pack('=IIh2x16I', version, uid, 1, *([20] * 16))

    def test_macos_xucred_gives_the_uid(self):
        self.assertEqual(agent.peer_uid(self.xucred(501), 'darwin'), 501)

    def test_macos_wrong_version_or_short_struct_is_refused(self):
        for raw in (self.xucred(501, version=1), b'', b'\0' * 7):
            with self.assertRaises(agent.Unavailable):
                agent.peer_uid(raw, 'darwin')

    def test_linux_ucred_gives_the_uid_and_a_wrong_size_is_refused(self):
        self.assertEqual(agent.peer_uid(struct.pack('=iII', 42, 1000, 1000), 'linux'), 1000)
        for raw in (b'', struct.pack('=iII', 42, 1000, 1000) + b'\0', b'\0' * 8):
            with self.assertRaises(agent.Unavailable):
                agent.peer_uid(raw, 'linux')

    def test_an_unsupported_platform_is_refused(self):
        from unittest.mock import Mock
        channel = Mock()
        with self.assertRaisesRegex(agent.Unavailable, 'this platform'):
            agent.socket_peer_uid(channel, 'freebsd14')
        channel.getsockopt.assert_not_called()
        with self.assertRaisesRegex(agent.Unavailable, 'this platform'):
            agent.peer_uid(self.xucred(501), 'win32')

    def test_the_socket_option_read_and_its_failure(self):
        from unittest.mock import Mock
        channel = Mock(); channel.getsockopt.return_value = self.xucred(501)
        self.assertEqual(agent.socket_peer_uid(channel, 'darwin'), 501)
        self.assertEqual(channel.getsockopt.call_args.args, (0, 1, agent.XUCRED_SIZE))
        channel.getsockopt.side_effect = OSError(22, 'Invalid argument')
        for platform in ('darwin', 'linux'):
            with self.assertRaisesRegex(agent.Unavailable, 'could not be identified'):
                agent.socket_peer_uid(channel, platform)

    def test_a_real_connection_reads_this_account(self):
        a, b = socket.socketpair(socket.AF_UNIX)
        with a, b:
            self.assertEqual(agent.socket_peer_uid(a), os.getuid())


class UnstoredOwnedPartnerTests(unittest.TestCase):
    """A thread Kerd starts with thread/start has no store row until its first
    turn starts (inferred 2026-11-12), so the first ask to an owned partner
    takes its project from the daemon; nothing else loses the store check."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.codex = FakeCodexHome(self.root)
        self.addCleanup(self.codex.close)
        self.app = agent.Agent(self.root)
        self.sid, self.rid = str(uuid.uuid4()), str(uuid.uuid4())
        self.bind(self.sid)
        sock = self.codex.home / 'app-server-control'; sock.mkdir()
        (sock / 'app-server-control.sock').touch()  # existence is all daemon_socket() checks
        self.calls = []

    def bind(self, sid, **changes):
        agent.atomic_json(self.app.folder('partners') / 'route-test.json',
                          {'alias': 'route-test', 'provider': 'codex', 'project': str(self.root),
                           'kind': 'partner', 'owned': True, 'id': sid, 'status': 'started', **changes})

    def fake_command(self, args, cwd=None, timeout=30):
        self.calls.append(args)
        return str(self.root) + '\n' if args[:2] == ['git', '-C'] else ''

    def ask(self, *responses, owned_partner=True, sid=None, fresh=True):
        from unittest.mock import MagicMock
        rpc = MagicMock(); rpc.__enter__.return_value = rpc
        rpc.call.side_effect = list(responses)
        with patch.object(agent, 'RPC', return_value=rpc) as ctor, \
             patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', sid or self.sid, 'Review it.', 'Reviewer', self.rid,
                                  fresh=fresh, owned_partner=owned_partner)
        return record, ctor, [c.args[0] for c in rpc.call.call_args_list]

    def view(self, cwd=None, status='notLoaded'):
        return {'thread': {'cwd': cwd or str(self.root), 'status': {'type': status}}}

    def test_an_owned_partner_with_no_store_row_is_queued_through_the_daemon(self):
        record, _, methods = self.ask(self.view(), {}, {'queuedSubmission': {'id': 'q1'}})
        self.assertEqual((record['status'], record['route']), ('queued', 'app-server'))
        self.assertEqual(methods, ['thread/read', 'thread/resume', 'thread/queue/add'])
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [], 'never codex queue')

    def test_a_loaded_unstored_owned_partner_is_queued_without_a_resume(self):
        record, _, methods = self.ask(self.view(status='idle'), {'queuedSubmission': {'id': 'q1'}})
        self.assertEqual(record['status'], 'queued')
        self.assertEqual(methods, ['thread/read', 'thread/queue/add'])

    def test_a_daemon_view_in_another_project_is_refused(self):
        record, _, methods = self.ask(self.view(cwd='/tmp'))
        self.assertIn('project identity changed', record['error'])
        self.assertEqual(methods, ['thread/read'])

    def test_no_daemon_view_is_refused_as_not_in_the_store(self):
        record, _, methods = self.ask(agent.Unavailable('no such thread'))
        self.assertIn('not in the local store', record['error'])
        self.assertEqual(methods, ['thread/read'])
        (self.codex.home / 'app-server-control' / 'app-server-control.sock').unlink()
        self.rid = str(uuid.uuid4())
        record, ctor, _ = self.ask()
        self.assertIn('not in the local store', record['error'])
        ctor.assert_not_called()

    def test_an_unusable_daemon_is_refused_as_not_in_the_store(self):
        with patch.object(agent, 'RPC', side_effect=agent.Unavailable('no socket')), \
             patch.object(agent, 'command', side_effect=self.fake_command):
            record = self.app.ask('codex', self.sid, 'Review it.', 'Reviewer', self.rid,
                                  fresh=True, owned_partner=True)
        self.assertIn('not in the local store', record['error'])

    def test_a_route_that_is_not_an_owned_partner_keeps_the_store_refusal(self):
        # live_target reads the daemon's view first; send_codex still refuses
        # before any send, as it did before this change.
        record, _, methods = self.ask(self.view(), {}, {'queuedSubmission': {'id': 'q1'}},
                                      owned_partner=False)
        self.assertIn('not in the local store', record['error'])
        self.assertEqual(methods, ['thread/read'])

    def test_owned_partner_without_a_binding_kerd_started_keeps_the_store_refusal(self):
        stranger = str(uuid.uuid4())
        for changes in ({'id': stranger}, {'owned': False}, {'kind': 'worker'},
                        {'provider': 'claude'}, {'project': '/tmp'}):
            self.bind(self.sid, **changes)
            self.rid = str(uuid.uuid4())
            record, ctor, _ = self.ask(self.view(), {}, {'queuedSubmission': {'id': 'q1'}})
            self.assertIn('not in the local store', record['error'], changes)
            ctor.assert_not_called()

    def test_an_owned_partner_with_an_archived_store_row_is_refused(self):
        self.codex.thread(self.sid, archived=1, source='vscode', thread_source=None)
        record, ctor, _ = self.ask(self.view(), {}, {'queuedSubmission': {'id': 'q1'}})
        self.assertIn('archived', record['error'])
        ctor.assert_not_called()

    def test_an_owned_partner_with_a_store_row_in_another_project_is_refused(self):
        self.codex.thread(self.sid, cwd='/tmp', source='vscode', thread_source=None)
        record, ctor, _ = self.ask(self.view(), {}, {'queuedSubmission': {'id': 'q1'}})
        self.assertIn('another project', record['error'])
        ctor.assert_not_called()


class LaterAskUnstoredPartnerTests(UnstoredOwnedPartnerTests):
    """Review r3 (2026-11-12): a later, non-fresh ask to the same unstored
    partner reaches the daemon too, and its reply is found once a rollout exists."""

    def later(self, *responses, **kwargs):
        return self.ask(*responses, fresh=False, **kwargs)

    def test_a_later_ask_to_an_unstored_owned_partner_is_queued_and_its_reply_found(self):
        record, _, methods = self.later(self.view(), {}, {'queuedSubmission': {'id': 'q1'}})
        self.assertEqual((record['status'], record['route']), ('queued', 'app-server'))
        self.assertEqual(methods, ['thread/read', 'thread/resume', 'thread/queue/add'])
        self.assertIsNone(record['log'])
        with patch.object(agent, 'command', side_effect=self.fake_command):
            self.assertEqual(self.app.status(self.rid)['status'], 'queued')  # no rollout yet
            log = self.codex.thread(self.sid, source='vscode', thread_source=None)
            begin, end = agent.markers(self.rid)
            with log.open('a') as f:
                f.write(json.dumps(codex_event(begin + '\nFinding: keep it.\n' + end)) + '\n')
            done = self.app.status(self.rid)
        self.assertEqual((done['status'], done['reply']), ('reply-received', 'Finding: keep it.'))

    def test_a_later_ask_to_a_sid_with_no_binding_still_fails_at_the_transcript(self):
        for owned_partner, changes in ((False, {}), (True, {'owned': False}), (True, {'id': str(uuid.uuid4())})):
            with self.subTest(owned_partner=owned_partner, **changes):
                self.bind(self.sid, **changes)
                self.rid = str(uuid.uuid4())
                with self.assertRaisesRegex(agent.Unavailable, 'transcript'):
                    self.later(self.view(), self.view(), {}, {'queuedSubmission': {'id': 'q1'}},
                               owned_partner=owned_partner)
                self.assertFalse((self.app.folder('requests') / (self.rid + '.json')).exists())

    def test_a_later_ask_to_an_owned_partner_with_a_row_reads_the_transcript(self):
        log = self.codex.thread(self.sid, source='vscode', thread_source=None)
        log.write_text(json.dumps(codex_event('earlier turn')) + '\n')
        real = agent.transcript
        with patch.object(agent, 'transcript', side_effect=real) as seen:
            record, _, methods = self.later(self.view(status='idle'), {'queuedSubmission': {'id': 'q1'}})
        seen.assert_called_once()
        self.assertEqual((record['log'], record['offset']), (str(log), log.stat().st_size))
        self.assertEqual(methods, ['thread/read', 'thread/queue/add'])


class FixtureIsolationTests(unittest.TestCase):
    """No class in the TuiRoute family may leave `agent.RPC` patched behind it.

    A leak here is invisible to the rest of the suite until a later test reads the
    module attribute, and it only occurs on a Python without the `is_started`
    double-start guard — which is CI's 3.12.3, not this machine. So the guard is
    removed for the duration of the check: asserting the invariant the way CI
    actually behaves is the whole point. Checking it any other way is what let the
    original defect ship green for one commit.

    Each nested run's result is checked as well as the attribute: a discarded result
    would let this test report green over hidden nested failures, which is the same
    false evidence it exists to catch.
    """

    FAMILY = ('TuiRouteTests', 'OneRouteOneSendTests', 'OpusReviewTests', 'FinalReviewTests')

    def test_no_class_leaves_agent_rpc_patched(self):
        import io
        from unittest import mock as _mock

        entered = _mock._patch.__enter__

        def without_guard(patcher):
            if getattr(patcher, 'is_started', False):
                patcher.is_started = False      # a Python before 3.12.8, i.e. CI
            return entered(patcher)

        _mock._patch.__enter__ = without_guard
        offenders = []
        try:
            for name in self.FAMILY:
                agent.RPC = REAL_RPC
                suite = unittest.defaultTestLoader.loadTestsFromTestCase(globals()[name])
                result = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(suite)
                # A discarded nested result would let this check pass green over hidden
                # failures, provided the attribute happened to end restored — the same
                # shape of false evidence it exists to catch.
                if not result.wasSuccessful():
                    offenders.append(f'{name} nested run was not clean: '
                                     f'{len(result.failures)} failed, {len(result.errors)} errored')
                if agent.RPC is not REAL_RPC:
                    offenders.append(f'{name} left agent.RPC as {type(agent.RPC).__name__}')
        finally:
            _mock._patch.__enter__ = entered
            agent.RPC = REAL_RPC

        self.assertEqual(offenders, [], '; '.join(offenders))


class AgentSecurityTests(QueueTests):
    """Prompts stay out of argv, the socket peer is the chosen session, an
    in-place log rewrite is caught, and each controller sends under its own name."""

    def assert_private_pointer(self, message, request, job):
        path = self.app.state / 'requests' / (request + '.prompt')
        self.assertNotIn(job, message, 'the prompt must not travel in process arguments')
        self.assertIn(str(path), message)
        self.assertIn(job, path.read_text())
        self.assertIn(agent.markers(request)[0], path.read_text())
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(list(path.parent.glob('*.tmp')), [], 'written by rename, no temp left')

    def test_claude_partner_launch_carries_only_a_pointer(self):
        prompt = self.root / 'prompt.md'
        prompt.write_text('Secret bounded job text')
        sid = str(uuid.uuid4())
        rows = [[], [{'id': sid, 'provider': 'claude', 'pid': 321, 'cwd': str(self.root)}]]
        with patch.object(agent, 'claude_sessions', side_effect=rows), \
                patch.object(agent, 'command', return_value='backgrounded · ' + sid[:8]) as launch, \
                patch.object(self.app, 'status', return_value={'status': 'submitted-unconfirmed'}):
            result = self.app.start('claude', 'partner', 'partner', prompt, 'Reviewer')
        args = launch.call_args.args[0]
        request = result['partner']['request_id']
        self.assertFalse(any('Secret bounded job text' in a for a in args))
        self.assert_private_pointer(args[args.index('{"crossSessionInbound":"accept"}') + 1],
                                    request, 'Secret bounded job text')

    def test_log_rewritten_in_place_at_equal_size_is_caught(self):
        self.append('earlier history ' * 8)
        self.ask()
        original = self.log.read_bytes()
        inode = self.log.stat().st_ino
        with self.log.open('r+b') as stream:  # same inode, same size, different bytes
            stream.write(original.replace(b'earlier', b'REWRITE'))
        self.answer('From a rewritten log')
        self.assertEqual(self.log.stat().st_ino, inode)
        record = self.app.status(self.rid)
        self.assertEqual(record['status'], 'observation-unavailable')
        self.assertIn('rewritten', record['error'])

    def test_unchanged_history_with_a_tail_still_reads_the_reply(self):
        self.append('earlier history ' * 8)
        self.ask()
        self.assertEqual(len(bytes.fromhex(agent.read_json(
            self.app.state / 'requests' / (self.rid + '.json'))['tail'])), 64)
        self.answer('Kept')
        self.assertEqual(self.app.status(self.rid)['reply'], 'Kept')

    def test_sender_is_per_controller_with_a_shared_fallback(self):
        controller = str(uuid.uuid4())
        with patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': controller}, clear=True):
            frame = json.loads(agent.claude_frame(self.sid, self.rid, 'x'))
        self.assertEqual(frame['from'], 'kerd-agent:' + controller[:8])
        with patch.dict(os.environ, {'CODEX_THREAD_ID': controller}, clear=True):
            self.assertEqual(agent.sender_label(), 'kerd-agent:' + controller[:8])
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(json.loads(agent.claude_frame(self.sid, self.rid, 'x'))['from'], 'kerd-agent')


class SocketPeerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        (self.home / 'sessions').mkdir()
        self.endpoint = self.home / 'peer.sock'
        self.sid, self.rid = str(uuid.uuid4()), str(uuid.uuid4())

    def tearDown(self):
        self.tmp.cleanup()

    def metadata(self, pid):
        agent.atomic_json(self.home / 'sessions' / (str(pid) + '.json'), {
            'sessionId': self.sid, 'pid': pid, 'cwd': str(self.home),
            'messagingSocketPath': str(self.endpoint)})

    def test_a_listener_that_is_not_the_session_process_receives_nothing(self):
        other = os.getppid()  # the metadata names another process; this one listens
        self.metadata(other)
        received = []
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(str(self.endpoint))
            server.listen(1)
            server.settimeout(3)
            def read():
                client, _ = server.accept()
                with client:
                    received.append(client.makefile('rb').read())
            thread = threading.Thread(target=read)
            thread.start()
            with patch.object(agent, 'claude_home', return_value=self.home):
                with self.assertRaisesRegex(agent.Unavailable, 'not the chosen session'):
                    agent.send_claude(self.home, {'id': self.sid, 'pid': other}, self.rid, 'Bounded')
            thread.join(timeout=4)
        self.assertEqual(received, [b''])

    def test_an_unreadable_or_unsupported_peer_is_refused_before_writing(self):
        pid = os.getpid()
        self.metadata(pid)
        self.endpoint.touch()
        actual_owned = agent.owned
        def owned(path, kind):
            return None if kind is agent.stat.S_ISSOCK else actual_owned(path, kind)
        for case in ('oserror', 'platform'):
            with patch.object(agent, 'claude_home', return_value=self.home), \
                 patch.object(agent, 'owned', side_effect=owned), \
                 patch.object(agent.socket, 'socket') as factory:
                channel = factory.return_value.__enter__.return_value
                if case == 'oserror':
                    channel.getsockopt.side_effect = OSError('unsupported')
                    context = patch.object(agent, 'peer_pid', wraps=agent.peer_pid)
                else:
                    context = patch.object(agent.sys, 'platform', 'plan9')
                with context, self.assertRaises(agent.Unavailable):
                    agent.send_claude(self.home, {'id': self.sid, 'pid': pid}, self.rid, 'Bounded')
                channel.sendall.assert_not_called()


class CodexQueuePointerTests(TuiRouteTests):
    def test_codex_queue_message_is_a_pointer_to_a_private_file(self):
        with patch.object(agent, 'command', side_effect=self.fake_command):
            self.app.ask('codex', self.sid, 'Secret review job', 'Reviewer', self.rid)
        args = [a for a in self.calls if a[:1] == ['codex']][0]
        message = args[args.index('--message') + 1]
        AgentSecurityTests.assert_private_pointer(self, message, self.rid, 'Secret review job')

    def test_a_failed_pointer_write_sends_nothing(self):
        with patch.object(agent, 'command', side_effect=self.fake_command), \
             patch.object(agent, 'private_text', side_effect=OSError(28, 'No space left')):
            record = self.app.ask('codex', self.sid, 'Secret review job', 'Reviewer', self.rid)
        self.assertEqual([a for a in self.calls if a[:1] == ['codex']], [])
        self.assertIn('error', record)


if __name__ == '__main__':
    unittest.main()
