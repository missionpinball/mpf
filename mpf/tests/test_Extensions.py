import os
from unittest.mock import patch
from mpf.core.config_loader import YamlMultifileConfigLoader
from mpf.tests.MpfTestCase import MpfTestCase


class TestExtensions(MpfTestCase):

    def get_config_file(self):
        return 'config.yaml'

    def get_machine_path(self):
        return 'tests/machine_files/extensions/'

    def setUp(self):
        orig_init = YamlMultifileConfigLoader.__init__

        def init_with_spec(loader_self, machine_path, configfile, load_cache, store_cache, extra_spec_files=None):
            spec = os.path.join(machine_path, 'extensions/example/example_spec.yaml')
            orig_init(loader_self, machine_path, configfile, False, False, extra_spec_files=[spec])

        with patch.object(YamlMultifileConfigLoader, '__init__', init_with_spec):
            super().setUp()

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

