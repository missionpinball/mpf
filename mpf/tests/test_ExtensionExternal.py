import os
import sys
import tempfile

from mpf.tests.MpfTestCase import MpfTestCase


class TestExternalPathExtension(MpfTestCase):

    def setUp(self):
        self._temp_dir = tempfile.TemporaryDirectory()
        self.ext_dir = os.path.join(self._temp_dir.name, 'ext_external')
        os.makedirs(os.path.join(self.ext_dir, 'modes', 'ext_mode', 'code'))
        os.makedirs(os.path.join(self.ext_dir, 'modes', 'ext_mode', 'config'))

        with open(os.path.join(self.ext_dir, 'ext_external_spec.yaml'), 'w', encoding='utf-8') as f:
            f.write('external_ext:\n  __valid_in__: machine\n  flag: single|bool|False\n')

        with open(os.path.join(self.ext_dir, 'ext_external.py'), 'w', encoding='utf-8') as f:
            f.write(
                'from mpf.core.mpf_controller import MpfController\n\n'
                'class ExternalController(MpfController):\n'
                '    module_name = "ExternalController"\n'
                '    config_name = "external_controller"\n'
            )

        with open(os.path.join(self.ext_dir, 'ext_external.yaml'), 'w', encoding='utf-8') as f:
            f.write(
                '#config_version=6\n'
                'mpf:\n'
                '  core_modules:\n'
                '    external_controller: ext_external.ext_external.ExternalController\n'
                'logging:\n'
                '  console:\n'
                '    external_controller: basic\n'
                '  file:\n'
                '    external_controller: full\n'
                'external_ext:\n'
                '  flag: True\n'
                'modes:\n'
                '  - ext_mode\n'
            )

        with open(os.path.join(self.ext_dir, 'modes', 'ext_mode', 'code', 'ext_mode.py'), 'w', encoding='utf-8') as f:
            f.write('from mpf.core.mode import Mode\n\nclass ExtMode(Mode):\n    pass\n')

        with open(os.path.join(self.ext_dir, 'modes', 'ext_mode', 'config', 'ext_mode.yaml'), 'w', encoding='utf-8') as f:
            f.write('#config_version=6\nmode:\n  code: ext_mode.ExtMode\n  game_mode: false\n')

        super().setUp()

    def tearDown(self):
        super().tearDown()
        if self._temp_dir.name in sys.path:
            sys.path.remove(self._temp_dir.name)
        self._temp_dir.cleanup()

    def get_config_file(self):
        return 'config.yaml'

    def get_machine_path(self):
        return 'tests/machine_files/extensions/'

    def get_extensions(self):
        return [self.ext_dir]

    def test_external_extension(self):
        self.assertTrue(hasattr(self.machine, 'external_controller'))
        self.assertTrue(self.machine.config['external_ext']['flag'])
        self.assertIn('ext_mode', self.machine.modes)
