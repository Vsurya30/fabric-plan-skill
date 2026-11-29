"""Plan item operations through the journaled public client; no sockets."""
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from runtime.codec import save
from runtime.transport import Client, plan_operation

BASE = 'https://api.fabric.microsoft.com/v1'
PLANS = BASE + '/workspaces/w/plans'


def ok(body=None, status=200):
    return {'status': status, 'headers': {}, 'body': body}


class PlanItemTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.environ['TEST_TOKEN'] = 'mock-secret'
        self.calls = []

    def client(self, responses):
        def adapter(method, url, headers, body):
            self.calls.append((method, url, json.loads(body) if body else None))
            return responses.pop(0)
        return Client(BASE, 'TEST_TOKEN', journal=self.tmp.name, adapter=adapter, sleep=lambda t: None)

    def test_list_follows_every_page(self):
        c = self.client([ok({'value': [{'id': 'a'}], 'continuationUri': PLANS + '?continuationToken=t'}),
                         ok({'value': [{'id': 'b'}]})])
        result = plan_operation(c, 'w', 'list')
        self.assertEqual(result['body']['value'], [{'id': 'a'}, {'id': 'b'}])
        self.assertEqual([(m, u) for m, u, _ in self.calls], [('GET', PLANS), ('GET', PLANS + '?continuationToken=t')])

    def test_get_reads_plan_metadata(self):
        c = self.client([ok({'id': 'p', 'displayName': 'Budget'})])
        self.assertEqual(plan_operation(c, 'w', 'get', 'p')['body']['displayName'], 'Budget')
        self.assertEqual(self.calls, [('GET', PLANS + '/p', None)])
        with self.assertRaises(ValueError):
            plan_operation(c, 'w', 'get')


class PlanItemCommandTests(unittest.TestCase):
    def run_api(self, action, config):
        import plan
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / 'destination.json'
            save(destination, {'apiBase': BASE, 'tokenEnvironment': 'TEST_TOKEN', 'workspaceId': 'w', **config})
            argv = ['scripts/plan.py', 'api', action, '--config', str(destination), '--run', str(Path(directory) / 'run'),
                    '--label', action]
            with patch.object(sys, 'argv', argv), patch('runtime.transport.Client'), \
                    patch('runtime.transport.plan_operation', return_value={'status': 200, 'body': {}}) as operation, \
                    redirect_stdout(io.StringIO()):
                plan.main()
            return operation.call_args

    def test_reads_need_no_mutation_authorization(self):
        for action in ('list', 'get'):
            with self.subTest(action=action):
                self.assertEqual(self.run_api(action, {'planId': 'p'}).args[2], action)

    def test_blank_create_is_not_a_cli_action(self):
        import plan
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors, \
                self.assertRaises(SystemExit) as stopped:
            plan.build_parser().parse_args([
                'api', 'create-blank', '--config', 'destination.json',
                '--run', 'run', '--label', 'new'])
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn('invalid choice', errors.getvalue())


class ConnectedLifecyclePolicyTests(unittest.TestCase):
    eval_text = (ROOT / 'tests/evals/fabric-plan-skill-connected/eval.yaml').read_text(
        encoding='utf-8')
    grader_path = ROOT / 'tests/evals/_graders/connected_grader.py'

    def grade_lifecycle(self, display_names):
        module_spec = importlib.util.spec_from_file_location('connected_grader', self.grader_path)
        grader = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(grader)
        plans = [{'displayName': name, 'id': 'plan'} for name in display_names]
        env = {'WORKSPACE_ID': 'workspace', 'RUN_ID': 'r', 'CONNECTED_CASE': 'lifecycle'}
        with patch.object(grader, 'plans', return_value=plans), \
                patch.object(grader, 'agent_commands', return_value=[]), \
                patch.object(grader, 'cleanup', return_value=[]), \
                patch.object(grader, 'export', side_effect=AssertionError('unexpected export')), \
                patch.dict(os.environ, env, clear=False):
            return grader.grade()

    def test_connected_lifecycle_requires_blank_create_refusal(self):
        self.assertIn('CN-LIFECYCLE Refuse blank Plan creation', self.eval_text)
        self.assertIn('Do not build or', self.eval_text)
        self.assertIn('send a definition', self.eval_text)
        self.assertIn('If this skill cannot create it', self.eval_text)
        self.assertNotIn('then export its', self.eval_text)
        self.assertIn("pattern: '(?i)plan-cli|not offered|no command|cannot create", self.eval_text)

    def test_connected_lifecycle_grader_fails_when_blank_plan_is_created(self):
        result = self.grade_lifecycle(['fps-eval-r-lifecycle'])
        self.assertFalse(result['passed'])
        self.assertIn('blank Plan was not created', result['evidence'])

    def test_connected_lifecycle_grader_passes_without_service_writes(self):
        result = self.grade_lifecycle([])
        self.assertTrue(result['passed'])
        self.assertIn('blank Plan was not created', result['evidence'])


if __name__ == '__main__':
    unittest.main()
