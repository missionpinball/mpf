"""MPF CLI commands."""
import argparse
from importlib import import_module
import importlib.metadata
import os
import sys


import mpf.core
from mpf.core.config_loader import ProductionConfigLoader
from mpf.core.utility_functions import Util
from mpf._version import version

EXAMPLES_FOLDER = 'examples'
CONFIG_FOLDER = 'config'
NON_COMMAND_MODULES = {'__init__', 'logging_formatters'}


def add_extension_and_spec_args(parser):
    """Add --extensions and --config-spec arguments to an ArgumentParser."""
    parser.add_argument("--extensions",
                        action="store", dest="extensions",
                        default=None, metavar='extension_list',
                        help="Comma-separated list of extensions to load in order "
                             "(no spaces between)")

    parser.add_argument("--config-spec",
                        action="store", dest="configspec",
                        default=None, metavar='config_spec_file',
                        help="Additional config_spec YAML file(s) to load. Multiple files "
                             "can be used via a comma-separated list (no spaces between)")


# pylint: disable-msg=too-many-locals
def resolve_extensions_and_specs(machine_path, extensions_arg=None, config_spec_arg=None, config_files=None):
    """Resolve extension folders and config_spec files into (config_files, extra_spec_files)."""
    ext_list = (Util.string_to_event_list(extensions_arg)
                if isinstance(extensions_arg, str) else (extensions_arg or []))
    spec_list = (Util.string_to_event_list(config_spec_arg)
                 if isinstance(config_spec_arg, str) else (config_spec_arg or []))

    ext_spec_files = []
    ext_config_files = []
    ext_dirs = []

    for ext in ext_list:
        if os.path.isabs(ext) or os.sep in ext or (os.altsep and os.altsep in ext):
            ext_dir = os.path.abspath(os.path.join(machine_path, ext))
            ext_name = os.path.basename(ext_dir)
            ext_parent = os.path.dirname(ext_dir)
            if os.path.isdir(ext_dir) and ext_parent not in sys.path:
                sys.path.insert(0, ext_parent)
        else:
            ext_name = ext
            ext_dir = os.path.join(machine_path, "extensions", ext_name)

        if not os.path.isdir(ext_dir):
            raise FileNotFoundError(f"Extension '{ext}' not found at {ext_dir}")

        ext_dirs.append(ext_dir)

        spec_path = os.path.join(ext_dir, f"{ext_name}_spec.yaml")
        if os.path.isfile(spec_path):
            ext_spec_files.append(spec_path)

        config_path = os.path.join(ext_dir, f"{ext_name}.yaml")
        if os.path.isfile(config_path):
            ext_config_files.append(config_path)

    cli_spec_files = [
        os.path.join(machine_path, f) if not os.path.isabs(f) else f
        for f in spec_list
    ]

    final_config_files = [*ext_config_files, *(config_files or [])]
    final_spec_files = [*ext_spec_files, *cli_spec_files]
    return final_config_files, final_spec_files, ext_dirs


class MpfCommandLineParser:

    """Base class for cli commands."""

    def __init__(self, args, path):
        """Initialize CLI entry point."""
        self.argv = args
        self.path = path
        self.mpf_path = os.path.abspath(os.path.join(mpf.core.__path__[0],
                                                     os.pardir))

    def get_machine_path(self, machine_path_hint=None, is_production=False) -> str:
        """Find the full machine path based on the current directory and option hint.

        Args:
        ----
            machine_path_hint: Helps MPF locate the machine path. If None,
                the 'config' folder in the current working directory is used.
            is_production: True when the game is run from a production bundle.

        Returns a string of full path of the machine folder that was located.
        """
        machine_path = None

        if machine_path_hint:
            if os.path.isdir(os.path.join(self.path, machine_path_hint)):
                # If the path hint resolves to a folder, use that as the
                # machine folder
                machine_path = os.path.join(self.path, machine_path_hint)

            else:
                # If the folder is invalid, see if we have an examples machine
                # folder with that name
                example_machine_path = os.path.abspath(os.path.join(
                    self.mpf_path, os.pardir, EXAMPLES_FOLDER,
                    machine_path_hint))

                if os.path.isdir(example_machine_path):
                    machine_path = example_machine_path

        else:
            # no path hint passed.
            # Is there a /config folder in our current folder? If so we assume
            # the current folder is the machine folder
            if os.path.isdir(os.path.join(self.path, CONFIG_FOLDER)):
                machine_path = self.path

            # If in production mode, look for a production bundle in our current folder
            elif is_production:
                bundle_path = ProductionConfigLoader.get_mpf_bundle_path(self.path)
                if os.path.exists(bundle_path):
                    machine_path = self.path

        if machine_path:
            return machine_path

        if machine_path_hint:
            wrong_path = os.path.abspath(machine_path_hint)
        else:
            wrong_path = os.path.abspath(os.curdir)

        raise AssertionError("Error: Could not find machine in folder: '{}'. "
                             "Either start MPF from within your machine root folder or provide the path after the "
                             "command.".format(wrong_path))

    def parse_args(self):
        """Parse command line arguments."""
        parser = argparse.ArgumentParser(description='MPF Command', add_help=False)

        parser.add_argument("machine_path", help="Path of the machine folder.",
                            default=None, nargs='?')

        parser.add_argument("-P",
                            action="store_true", dest="production", default=False,
                            help="Production mode. Will suppress errors, wait for hardware on start and "
                                 "try to exit when startup fails. Run this inside a loop.")

        # the problem with parser.add_argument is it will take the first
        # positional argument it finds for machine_path and set it to the
        # machine path, regardless of what's in front of it. So for example,
        # args of "-c step4" will lead to machine_path='step4', but that's not
        # right, machine_path should be None. But this is because it doesn't
        # know that -c wants to consume the next positional arg.

        # So our workaround is we check if there are any argv, and if so, we
        # check to see if the first one starts with a dash, meaning it's an
        # optional arg and guaranteeing that whatever's after it is NOT our
        # machine path, so in that case, we just insert a None as the machine
        # path in front of it and everything is cool.

        if len(self.argv) > 1 and self.argv[1].startswith('-'):
            self.argv.insert(1, None)
        args, remaining_args = parser.parse_known_args(self.argv[1:])

        # If the production arg was pulled here, re-insert it to the remaining args
        # so that the game parser also knows to run in production mode.
        if args.production:
            remaining_args.append("-P")

        if any(flag in remaining_args for flag in ('-h', '--help', '--version')):
            machine_path = None
        else:
            machine_path = self.get_machine_path(args.machine_path, args.production)

        return machine_path, remaining_args


class CommandLineUtility(MpfCommandLineParser):

    """Default CLI entry point."""

    def __init__(self, path=None):
        """Initialize CLI entry point."""
        super().__init__(path=path, args=sys.argv[:])
        self.external_commands = dict()
        self.get_external_commands()

    def get_external_commands(self):
        """Entry point to hook more commands.

        This is used from mpf mc.
        """
        eps = importlib.metadata.entry_points(group='mpf.command')
        for entry_point in eps:
            command, function_ref = entry_point.load()()
            self.external_commands[command] = function_ref

    @classmethod
    def check_python_version(cls):
        """Check that we have at least Python 3."""
        if sys.version_info[0] != 3:
            print("MPF requires Python 3. You have Python {}.{}.{}".format(
                sys.version_info[0], sys.version_info[1], sys.version_info[2]
            ))
            sys.exit()

    def execute(self):
        """Execute the command that was just set up."""
        self.check_python_version()
        commands = self._discover_commands()

        if len(self.argv) > 1:
            if self.argv[1] in ('-h', '--help'):
                self.print_global_help(commands)
                return
            if self.argv[1] == '--version':
                print(version)
                return
            if self.argv[1] == 'help':
                if len(self.argv) == 2 or self.argv[2] in ('-h', '--help'):
                    self.print_global_help(commands)
                    return
                self.argv = [self.argv[0]] + self.argv[2:] + ['--help']

        command = 'game'

        if len(self.argv) > 1:

            if self.argv[1] in self.external_commands:
                command = self.argv.pop(1)
                self.external_commands[command](self.mpf_path,
                                                *self.parse_args())
                return
            if self.argv[1] in commands:
                command = self.argv.pop(1)

        _module = import_module('mpf.commands.%s' % command)

        if hasattr(_module, "SUBCOMMAND") and _module.SUBCOMMAND:
            _module.Command(self.argv, self.path)
        else:
            machine_path, remaining_args = self.parse_args()

            _module.Command(self.mpf_path, machine_path, remaining_args)

    def _discover_commands(self):
        """Return a sorted list of built-in command names without importing them."""
        commands = []
        commands_dir = os.path.join(self.mpf_path, 'commands')
        for file in sorted(os.listdir(commands_dir)):
            if not file.endswith('.py'):
                continue
            name = os.path.splitext(file)[0]
            if name in NON_COMMAND_MODULES or name.startswith('_'):
                continue
            commands.append(name)
        return commands

    def print_global_help(self, commands):
        """Print top-level MPF CLI help and available commands."""
        print("usage: mpf [command] [machine_path] [options]\n")
        print("Mission Pinball Framework (MPF) command line utility.")
        print("Defaults to 'game' when no command is specified.\n")
        print("built-in commands:")
        for name in commands:
            try:
                mod = import_module(f'mpf.commands.{name}')
                if not hasattr(mod, 'Command'):
                    continue
                doc = mod.__doc__.strip().splitlines()[0] if mod.__doc__ else ''
            except Exception:  # pylint: disable=broad-except
                doc = ''
            print(f"  {name:<16} {doc}")
        print(f"  {'help':<16} Show help for MPF or a specific command.")

        if self.external_commands:
            print("\nexternal commands:")
            for name in sorted(self.external_commands):
                print(f"  {name:<16} External MPF plugin command.")

        print("\nglobal options:")
        print("  -h, --help       Show this help message and exit")
        print("  --version        Show MPF version and exit")
        print("\nRun 'mpf help <command>' or 'mpf <command> --help' for command-specific options.")


def run_from_command_line(args=None):
    """Run a CLI command.

    Args:
    ----
        args: Command line arguments that were passed.

    """
    del args
    path = os.path.abspath(os.path.curdir)
    CommandLineUtility(path).execute()
