import os
import unittest

from mpf.commands import resolve_extensions_and_specs
from mpf.tests.MpfTestCase import MpfTestCase


class TestExtensions(MpfTestCase):

    def get_config_file(self):
        return 'config.yaml'

    def get_extensions(self):
        return ['example']

    def get_machine_path(self):
        return 'tests/machine_files/extensions/'

    def test_extensions(self):
        from extensions.example.example import ExampleController

        self.advance_time_and_run()

        self.assertTrue(hasattr(self.machine, 'example_controller'))
        self.assertIsInstance(self.machine.example_controller, ExampleController)
        self.assertEqual(
            'Custom extension controller active!',
            self.machine.config['example']['greeting']
        )
        self.assertIn('my_test_device', self.machine.example_devices)
        self.assertEqual(5, self.machine.example_devices['my_test_device'].multiplier)

        self.mock_event('example_hook_working')
        self.machine.events.post('mode_attract_started')
        self.advance_time_and_run()
        self.assertEventCalled('example_hook_working')


class TestConfigSpec(TestExtensions):

    def get_config_file(self):
        return 'config_spec_only.yaml'

    def get_extensions(self):
        return []

    def get_config_spec(self):
        return ['extensions/example/example_spec.yaml']


class TestResolveExtensionsAndSpecs(unittest.TestCase):

    def test_resolve_order_and_missing_extension(self):
        machine_path = os.path.abspath(os.path.join(
            os.path.dirname(__file__), 'machine_files', 'extensions'))

        config_files, spec_files = resolve_extensions_and_specs(
            machine_path,
            extensions_arg='example',
            config_spec_arg='extensions/example/example_spec.yaml',
            config_files=['config.yaml']
        )

        # Extension config precedes machine config; extension spec precedes standalone spec
        self.assertEqual([
            os.path.join(machine_path, 'extensions', 'example', 'example.yaml'),
            'config.yaml',
        ], config_files)
        self.assertEqual([
            os.path.join(machine_path, 'extensions', 'example', 'example_spec.yaml'),
            os.path.join(machine_path, 'extensions/example/example_spec.yaml'),
        ], spec_files)

        with self.assertRaises(FileNotFoundError):
            resolve_extensions_and_specs(machine_path, extensions_arg='nonexistent_extension')
