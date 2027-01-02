"""Base module for running tests."""
import argparse
import os
import re
import sys
import unittest

from mpf.commands import MpfCommandLineParser
from mpf.tests.MpfDocTestCase import MpfDocTestCase, MpfDocTestCaseNoFakeGame

SUBCOMMAND = True


class Command(MpfCommandLineParser):

    """Run a text unit test from cli."""

    def __init__(self, args, path):  # pylint: disable=too-many-locals
        """Parse args."""
        super().__init__(args, path)
        parser = argparse.ArgumentParser(prog="mpf test", description="Run a text unit test from CLI.")

        parser.add_argument("test_file", help="Path to the test file to execute.")

        parser.add_argument("-v", help="verbose",
                            default=False, action="store_true", dest="verbose")

        args = parser.parse_args(self.argv[1:])
        test_file = args.test_file

        with open(test_file, encoding="utf-8") as f:
            test_string = f.read()

        base_dir = os.path.dirname(os.path.abspath(test_file))
        suite = unittest.TestSuite()
        simulation = "##! no_simulation" not in test_string

        if ".. code-block:: mpf-config" in test_string:
            print("Parsing documentation page")
            blocks = re.finditer(".. code-block:: (?P<type>mpf-config)\n\n(?P<code>( {2,4}[^\n]+|\n)+)",
                                 test_string)
            if not blocks:
                raise AssertionError("Could not parse tests.")

            for num, block in enumerate(blocks):
                text = block.group("code")
                indent_len = None
                test_case = ''
                for line in text.split("\n"):
                    if indent_len is None:
                        indent = re.search("^( )+", line)
                        if not indent:
                            raise AssertionError("Block {} (starting at 0) is incorrectly indented.".format(num))
                        indent_len = len(indent.group(0))
                    test_case += line[indent_len:] + "\n"
                if "##! no_fake_game" in test_case:
                    test = MpfDocTestCaseNoFakeGame(config_string=test_case, base_dir=base_dir,
                                                    simulation=simulation)
                else:
                    test = MpfDocTestCase(config_string=test_case, base_dir=base_dir, simulation=simulation)
                test._testMethodDoc = "Block {} (starting at 0)".format(num)
                suite.addTest(test)
        else:
            print("Parsing single test")

            if "##! no_fake_game" in test_string:
                test = MpfDocTestCaseNoFakeGame(config_string=test_string, base_dir=base_dir, simulation=simulation)
            else:
                test = MpfDocTestCase(config_string=test_string, base_dir=base_dir, simulation=simulation)
            suite.addTest(test)

        result = unittest.TextTestRunner(verbosity=1 if not args.verbose else 99).run(suite)

        sys.exit(not result.wasSuccessful())
