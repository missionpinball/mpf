"""End-to-end subprocess tests for MPF CLI --help and help subcommand handling."""

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from mpf.commands import CommandLineUtility

# Core built-in subcommands that do not require optional GUI runtimes (like kivy/mpf-mc)
COMMANDS = (
    "both",
    "build",
    "diagnosis",
    "game",
    "hardware",
    "init",
    "service",
    "test",
)


def _mpf_cmd() -> list[str]:
    """Return argv prefix to invoke the MPF CLI."""
    mpf_bin = shutil.which("mpf")
    if mpf_bin:
        return [mpf_bin]
    return [
        sys.executable,
        "-c",
        (
            "import importlib.metadata; "
            "importlib.metadata.entry_points(group='console_scripts', name='mpf')['mpf'].load()()"
        ),
    ]


class TestCliHelp(unittest.TestCase):

    """Verify CLI help flags and subcommands across built-in MPF commands."""

    def _run_help(self, *args: str) -> str:
        cmd = [*_mpf_cmd(), *args]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        self.assertEqual(
            res.returncode,
            0,
            f"{cmd} exited with {res.returncode}\nSTDERR:\n{res.stderr}",
        )
        self.assertTrue(res.stdout.strip(), f"{cmd} produced empty stdout")
        return res.stdout

    @staticmethod
    def _write_dump(dump_dir: pathlib.Path, filename: str, sections: list[tuple[str, str]]) -> None:
        dump_dir.mkdir(parents=True, exist_ok=True)
        body = "\n\n".join(f"=== {title} ===\n\n{text.strip()}" for title, text in sections)
        (dump_dir / filename).write_text(body + "\n", encoding="utf-8")

    def test_default_help_does_not_delegate_to_game(self) -> None:
        """Default `mpf --help` and `mpf help` show top-level help, not `mpf game` help."""
        dash_help = self._run_help("--help")
        sub_help = self._run_help("help")

        for out in (dash_help, sub_help):
            self.assertIn("mpf", out.lower())
            # `mpf game` specific flags should not appear in top-level help
            self.assertNotIn("--no-sound", out)

        if dump_dir := os.environ.get("MPF_HELP_DUMP_DIR"):
            self._write_dump(
                pathlib.Path(dump_dir),
                "default.txt",
                [("mpf --help", dash_help), ("mpf help", sub_help)],
            )

    def test_all_subcommands_help(self) -> None:
        """Every built-in command supports both `<cmd> --help` and `help <cmd>`."""
        default_help = self._run_help("--help")
        dump_dir_env = os.environ.get("MPF_HELP_DUMP_DIR")
        dump_dir = pathlib.Path(dump_dir_env) if dump_dir_env else None

        for cmd in COMMANDS:
            with self.subTest(command=cmd):
                dash_out = self._run_help(cmd, "--help")
                sub_out = self._run_help("help", cmd)

                self.assertIn("--help", dash_out)
                self.assertEqual(dash_out, sub_out)
                # Ensure subcommand help did not silently fall back to top-level help
                self.assertNotEqual(dash_out, default_help)

                if dump_dir is not None:
                    self._write_dump(
                        dump_dir,
                        f"{cmd}.txt",
                        [(f"mpf {cmd} --help", dash_out), (f"mpf help {cmd}", sub_out)],
                    )

    def test_external_command_subcommands(self) -> None:
        """External plugin commands receive subcommand args even without a machine folder."""

        with tempfile.TemporaryDirectory() as tmpdir:
            # subcommand passed outside any machine folder (e.g. `mpf gmc init --help`)
            received = []
            with patch.object(sys, "argv", ["mpf", "gmc", "init", "--help"]), \
                 patch.object(CommandLineUtility, "get_external_commands",
                    lambda self: self.external_commands.update({"gmc": lambda *a: received.append(a)})):
                CommandLineUtility(path=tmpdir).execute()

            self.assertEqual(len(received), 1)
            self.assertIsNone(received[0][1])
            self.assertEqual(received[0][2], ["init", "--help"])

            # subcommand passed without -h outside a machine folder (`mpf gmc config --global`)
            received.clear()
            with patch.object(sys, "argv", ["mpf", "gmc", "config", "--global"]), \
                 patch.object(CommandLineUtility, "get_external_commands",
                    lambda self: self.external_commands.update({"gmc": lambda *a: received.append(a)})):
                CommandLineUtility(path=tmpdir).execute()

            self.assertEqual(len(received), 1)
            self.assertIsNone(received[0][1])
            self.assertEqual(received[0][2], ["config", "--global"])

            # valid machine folder followed by subcommand (`mpf gmc my_machine init`)
            machine_dir = os.path.join(tmpdir, "my_machine")
            os.makedirs(os.path.join(machine_dir, "config"))
            received.clear()
            with patch.object(sys, "argv", ["mpf", "gmc", "my_machine", "init"]), \
                 patch.object(CommandLineUtility, "get_external_commands",
                    lambda self: self.external_commands.update({"gmc": lambda *a: received.append(a)})):
                CommandLineUtility(path=tmpdir).execute()

            self.assertEqual(len(received), 1)
            self.assertEqual(received[0][1], machine_dir)
            self.assertEqual(received[0][2], ["init"])
