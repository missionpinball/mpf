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

    def _assert_base_extension_loaded(self):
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

    def test_extensions(self):
        from extensions.example.modes.example_mode.code.example_mode import ExampleMode

        self._assert_base_extension_loaded()

        # Verify extension-level and mode-level shows load
        self.assertIn('example_root_show', self.machine.shows)
        self.assertIn('example_mode_show', self.machine.shows)

        # Verify extension-bundled mode config & Python class loaded and run
        self.assertIn('example_mode', self.machine.modes)
        self.assertIsInstance(self.machine.modes['example_mode'], ExampleMode)
        self.assertModeNotRunning('example_mode')

        self.mock_event('example_mode_hook_working')
        self.post_event('start_example_mode')
        self.assertModeRunning('example_mode')
        self.assertEventCalled('example_mode_hook_working')

        self.post_event('stop_example_mode')
        self.assertModeNotRunning('example_mode')

class TestConfigSpec(TestExtensions):

    def get_config_file(self):
        return 'config_spec_only.yaml'

    def get_extensions(self):
        return []

    def get_config_spec(self):
        return ['extensions/example/example_spec.yaml']

    def test_extensions(self):
        self._assert_base_extension_loaded()

class TestResolveExtensionsAndSpecs(unittest.TestCase):

    def test_resolve_order_and_missing_extension(self):
        machine_path = os.path.abspath(os.path.join(
            os.path.dirname(__file__), 'machine_files', 'extensions'))

        config_files, spec_files, ext_dirs = resolve_extensions_and_specs(
            machine_path,
            extensions_arg='example',
            config_spec_arg='extensions/example/example_spec.yaml',
            config_files=['config.yaml']
        )

        self.assertEqual([
            os.path.join(machine_path, 'extensions', 'example', 'example.yaml'),
            'config.yaml',
        ], config_files)
        self.assertEqual([
            os.path.join(machine_path, 'extensions', 'example', 'example_spec.yaml'),
            os.path.join(machine_path, 'extensions/example/example_spec.yaml'),
        ], spec_files)
        self.assertEqual([
            os.path.join(machine_path, 'extensions', 'example'),
        ], ext_dirs)

        with self.assertRaises(FileNotFoundError):
            resolve_extensions_and_specs(machine_path, extensions_arg='nonexistent_extension')
