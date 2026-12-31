#!/usr/bin/python
if __name__ == "__main__":
    import unittest
    import sys
    import argparse
    from mpf.tests.MpfTestCase import MpfTestCase

    parser = argparse.ArgumentParser(description='Run tests for a machine')

    parser.add_argument("machine_path", help="Path of the machine folder.")

    parser.add_argument("-v",
                        action="store_const", dest="verbosity", const=2,
                        default=1, help="Enables verbose logging")

    parser.add_argument("--seed",
                        action="store", dest="seed", default=None,
                        help="Seed for the root randomizer.")

    args = parser.parse_args()

    if args.seed is not None:
        MpfTestCase.default_seed = args.seed

    sys.path.insert(0, 'machine_files/' + args.machine_path + "/")

    all_tests = unittest.TestLoader().discover('machine_files/' + args.machine_path + "/")
    unittest.TextTestRunner(verbosity=args.verbosity).run(all_tests)
