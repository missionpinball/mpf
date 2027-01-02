"""Command to start the MPF game engine."""

import argparse
import errno
import importlib.util
import os
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import datetime
import logging
from logging.handlers import QueueHandler, SysLogHandler

from queue import Queue

from mpf.core.crash_reporter import report_crash
from mpf.core.machine import MachineController
from mpf.core.utility_functions import Util
from mpf.core.config_loader import YamlMultifileConfigLoader, ProductionConfigLoader
from mpf.commands.logging_formatters import JSONFormatter
from mpf.exceptions.config_file_error import ConfigFileError


CONSOLE_LOG_FORMAT = '%(asctime)s.%(msecs)03d : %(levelname)s [%(name)s] %(message)s'
CONSOLE_DATE_FORMAT = '%H:%M:%S'


class Command:

    """Runs the mpf game."""

    # pylint: disable-msg=too-many-locals,too-many-statements
    def __init__(self, mpf_path, machine_path, args):
        """Run mpf game."""
        del mpf_path
        self.machine = None
        self._sigint_count = 0

        parser = argparse.ArgumentParser(
            description='Starts the MPF game engine',
            formatter_class=UppercaseHelpFormatter
        )

        parser.add_argument(
            "--color",
            nargs="?",
            const="basic",
            default=None,
            choices=("none", "basic"),
            dest="color",
            help="Console ANSI color mode: none, basic (default mode when using --color: basic).",
        )
        parser.add_argument(
            "--no-color",
            action="store_const",
            const="none",
            dest="color",
            help="Disable ANSI colorized console output. (Sets color mode: none)",
        )

        parser.add_argument(
            "-a",
            action="store_true",
            dest="no_load_cache",
            help="Forces the config to be loaded from files and not cache"
        )

        parser.add_argument(
            "-A",
            action="store_false",
            dest="create_config_cache",
            help="Does not create the cache config files"
        )

        parser.add_argument(
            "-b",
            action="store_false",
            dest="bcp",
            default=True,
            help="Runs MPF without making a connection attempt to a BCP Server (e.g. skip the MC)"
        )

        parser.add_argument(
            "-c",
            action="store",
            dest="configfile",
            default="config.yaml",
            metavar='config_file',
            help="The name of a config file to load. Default is config.yaml."
                 "Multiple files can be used via a comma-separated list (no spaces between)"
        )

        parser.add_argument(
            "-e",
            action="store_false",
            dest="echo_args",
            default=True,
            help="Stop logging the raw command line arguments on startup."
        )

        parser.add_argument(
            "-f",
            action="store_true",
            dest="force_assets_load",
            default=False,
            help="Load all assets upon startup. Useful for "
                 "ensuring all assets are set up properly during development."
        )

        parser.add_argument(
            "-l",
            action="store",
            dest="logfile",
            metavar='file_name',
            default=os.path.join("logs", datetime.datetime.now().strftime(
                    "%Y-%m-%d-%H-%M-%S-mpf-" + socket.gethostname() + ".log")),
            help="The name (and path) of the log file")

        parser.add_argument(
            "-p",
            action="store_true",
            dest="pause",
            default=False,
            help="Pause the terminal window on exit. Useful "
                 "when launching in a separate window so you can "
                 "see any errors before the window closes.")

        parser.add_argument(
            "-P",
            action="store_true",
            dest="production",
            default=False,
            help="Production mode. Will suppress errors, wait for hardware on start "
                 "and try to exit when startup fails. Run this inside a loop.")

        parser.add_argument(
            "-t",
            action="store_false",
            dest='text_ui',
            default=True,
            help="Use the ASCII test-based UI"
        )

        parser.add_argument(
            "-v",
            action="store_const",
            dest="loglevel",
            const=logging.DEBUG,
            default=15,
            help="Enables verbose logging to the log file"
        )

        parser.add_argument(
            "-V",
            action="store_const",
            dest="consoleloglevel",
            const=logging.DEBUG,
            default=logging.INFO,
            help="Enables verbose logging to the console. DO NOTE: you must also use -v for this to work."
        )

        parser.add_argument(
            "-x",
            action="store_const",
            dest="force_platform",
            const='virtual',
            help="Forces the virtual platform to be used for all devices"
        )

        parser.add_argument(
            "-X",
            action="store_const",
            dest="force_platform",
            const='smart_virtual',
            help="Forces the smart virtual platform to be used for all devices"
        )

        parser.add_argument(
            "--vpx",
            action="store_const",
            dest="force_platform",
            const='virtual_pinball',
            help="Forces the virtual_pinball platform to be used for all devices"
        )

        parser.add_argument(
            "--json-logging",
            action="store_true",
            dest="jsonlogging",
            default=False,
            help="Enables json logging to file."
        )

        parser.add_argument(
            "--syslog_address",
            action="store",
            dest="syslog_address",
            help="Log to the specified syslog address. This can be a domain socket "
                 "such as /dev/og on Linux or /var/run/syslog on Mac. Alternatively, "
                 "you an specify host:port for remote logging over UDP.")

        parser.add_argument(
            "-pit",
            action="store",
            dest="platform_integration_test",
            metavar='pit_file',
            default=False,
            help="Runs a platform integration test"
        )

        parser.add_argument(
            "-m",
            "--monitor",
            nargs="?",
            const="",
            default=None,
            metavar="MONITOR_ARGS",
            dest="monitor",
            help="Launch MPF Monitor alongside MPF, optionally passing quoted args (e.g. --monitor='-c custom -is')."
        )

        # The following are just included for full compatibility with mc
        # which is needed when using "mpf both".

        parser.add_argument("-L",
                            action="store", dest="mc_file_name",
                            metavar='mc_file_name',
                            default=None, help=argparse.SUPPRESS)

        parser.add_argument("--no-sound",
                            action="store_true", dest="no_sound", default=False)

        self.args = parser.parse_args(args)
        self.args.configfile = Util.string_to_event_list(self.args.configfile)

        try:
            os.makedirs(os.path.join(machine_path, 'logs'))
        except OSError as exception:
            if exception.errno != errno.EEXIST:
                raise

        full_logfile_path = os.path.join(machine_path, self.args.logfile)

        try:
            os.remove(full_logfile_path)
        except OSError:
            pass

        if self.args.text_ui:
            console_log = logging.NullHandler()
            console_log.setLevel(logging.ERROR)
        else:
            console_log = logging.StreamHandler()
            if self.args.production:
                console_log.setLevel(logging.ERROR)
            else:
                console_log.setLevel(self.args.consoleloglevel)

        color_mode = self.args.color
        console_log.setFormatter(self._get_console_formatter(color_mode))

        console_log.addFilter(ConsoleCustomLevelFilter())

        # initialize async handler for console
        console_log_queue = Queue()
        console_queue_handler = QueueHandler(console_log_queue)
        self.console_queue_listener = logging.handlers.QueueListener(
            console_log_queue, console_log, respect_handler_level=True)
        self.console_queue_listener.start()

        # initialize file log
        file_log = logging.FileHandler(full_logfile_path)
        if self.args.jsonlogging:
            formatter = JSONFormatter()
        else:
            formatter = logging.Formatter('%(asctime)s : %(levelname)s : %(name)s : %(message)s')
        file_log.setFormatter(formatter)
        file_log.addFilter(FileCustomLevelFilter())

        # initialize async handler for file log
        file_log_queue = Queue()
        file_queue_handler = QueueHandler(file_log_queue)
        self.file_queue_listener = logging.handlers.QueueListener(
            file_log_queue, file_log)
        self.file_queue_listener.start()

        # add loggers
        logger = logging.getLogger()
        logger.addHandler(console_queue_handler)
        logger.addHandler(file_queue_handler)
        logger.setLevel(self.args.loglevel)
        logger.info("Loading config.")

        if self.args.syslog_address:
            try:
                host, port = self.args.syslog_address.split(":")
            except ValueError:
                syslog_logger = SysLogHandler(self.args.syslog_address)
            else:
                syslog_logger = SysLogHandler((host, int(port)))

            logger.addHandler(syslog_logger)

        signal.signal(signal.SIGINT, self.sigint_handler)

        if self.args.echo_args:
            raw_cmd = " ".join(args) if args else "[None]"
            logger.info("Raw command line: %s", raw_cmd)

        if not self.args.production:
            config_loader = YamlMultifileConfigLoader(machine_path, self.args.configfile,
                                                      not self.args.no_load_cache, self.args.create_config_cache)
        else:
            config_loader = ProductionConfigLoader(machine_path)

        try:
            config = config_loader.load_mpf_config()
        except ConfigFileError as e:
            self.restore_logger()
            logger.error("Error while parsing config: %s", e)
            report_crash(e, "config_parsing", {})
            self.exit(exit_code=1)

        if self.args.monitor is not None:
            self._start_monitor(machine_path, self.args.monitor)

        try:
            self.machine = MachineController(vars(self.args), config)
            self.machine.add_crash_handler(self.restore_logger)
            success = self.machine.run()
            logging.info("MPF run loop ended.")
            self.exit(exit_code=0 if success else 1)

        # pylint: disable-msg=broad-except
        except Exception as e:
            self.exit(exception=e)

    def sigint_handler(self, signum=None, frame=None):
        """Handle SIGINT."""
        del signum, frame
        if self.machine:
            self.machine.error_log("SIGINT received")
        self._sigint_count += 1
        if self._sigint_count > 1:
            self.exit("Received second SIGINT. Will exit ungracefully!")
        elif self.machine:
            self.machine.stop("SIGINT or keyboard interrupt")
        else:
            self.exit("Shutdown because of SIGINT or keyboard interrupt.")

    def restore_logger(self):
        """Restore logger."""
        if self.args.text_ui:
            # Re-enable console logging
            logger = logging.getLogger()
            logger.addHandler(logging.StreamHandler())

    def exit(self, exception=None, exit_code=None):
        """Handle MPF exit from either a clean shutdown or from a crash.

        Cleanly shuts down logging and restores the console window if the Text
        UI option is used.
        """
        if isinstance(exception, BaseException):
            logging.exception(exception)
            if exit_code is None:
                exit_code = 1
        elif exception:
            logging.info(exception)

        if self.console_queue_listener:
            self.console_queue_listener.stop()
            self.console_queue_listener = None
        if self.file_queue_listener:
            self.file_queue_listener.stop()
            self.file_queue_listener = None

        logging.shutdown()

        if self.args.pause:
            input('Press ENTER to continue...')     # nosec

        sys.exit(exit_code or 0)

    def _start_monitor(self, machine_path, monitor_args=""):
        """Launch MPF Monitor as a detached child process for the given machine path."""
        if importlib.util.find_spec("mpfmonitor") is None:
            raise ModuleNotFoundError(
                "Unable to launch MPF Monitor because 'mpf-monitor' is not installed in this Python environment."
            )

        extra_args = shlex.split(monitor_args) if monitor_args else []
        monitor_bin = shutil.which("mpf-monitor")
        if monitor_bin:
            cmd = [monitor_bin, machine_path, *extra_args]
        else:
            cmd = [
                sys.executable, "-c",
                "from mpfmonitor.commands.monitor import Command; Command.from_cli()",
                machine_path, *extra_args,
            ]

        popen_kwargs = {"cwd": machine_path}
        if sys.platform == "win32":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            popen_kwargs["start_new_session"] = True

        # pylint: disable-msg=consider-using-with
        subprocess.Popen(cmd, **popen_kwargs)

    def _get_console_formatter(self, color_mode):
        """Return the console logging formatter for the selected color mode."""
        if color_mode is None:
            if os.environ.get("NO_COLOR"):
                color_mode = "none"
            elif os.environ.get("FORCE_COLOR"):
                color_mode = "basic"
            elif sys.stderr.isatty() and os.environ.get("TERM") != "dumb":
                color_mode = "none"
            else:
                color_mode = "none"

        if color_mode != "none" and sys.platform == "win32":
            os.system("")  # Enable ANSI VT100 escape processing in Windows consoles

        if color_mode == "basic":
            return LevelColorFormatter(CONSOLE_LOG_FORMAT, CONSOLE_DATE_FORMAT)
        return logging.Formatter(CONSOLE_LOG_FORMAT, CONSOLE_DATE_FORMAT)


class ConsoleCustomLevelFilter(logging.Filter):

    """Filters out custom levels meant strictly for files."""

    def filter(self, record):
        """Filters: 11 = DEBUG (File Only), 21 = INFO (File Only)."""
        if record.levelno in (11, 21):
            return False
        return True


class FileCustomLevelFilter(logging.Filter):

    """Filters out custom levels meant strictly for console."""

    def filter(self, record):
        """Filters: 12 = DEBUG (Console Only), 22 = INFO (Console Only)."""
        if record.levelno in (12, 22):
            return False
        return True


class LevelColorFormatter(logging.Formatter):

    """ANSI formatter that colorizes log level tags."""

    RESET = "\033[0m"

    LEVEL_COLORS = {
        logging.DEBUG: "\033[36m",       # Cyan
        logging.WARNING: "\033[33m",     # Yellow
        logging.ERROR: "\033[31m",       # Red
        logging.CRITICAL: "\033[1;31m",  # Bold Red
    }

    def format(self, record):
        """Colorize non-INFO log level tags."""
        base_level = (record.levelno // 10) * 10
        color = self.LEVEL_COLORS.get(base_level)

        if not color:
            return super().format(record)

        orig_levelname = record.levelname
        record.levelname = f"{color}{orig_levelname}{self.RESET}"
        try:
            return super().format(record)
        finally:
            record.levelname = orig_levelname


class UppercaseHelpFormatter(argparse.HelpFormatter):

    """Appends (uppercase) to single-letter uppercase flags in --help."""

    def _format_action_invocation(self, action):
        invocation = super()._format_action_invocation(action)
        if any(len(opt) == 2 and opt[0] == '-' and opt[1].isupper() for opt in action.option_strings):
            return f"{invocation} (uppercase)"
        return invocation
