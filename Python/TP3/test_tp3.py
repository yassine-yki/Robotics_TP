"""Repeatable offline checks of the reconstructed solution and its move log."""
import contextlib
import io
import unittest

from cobot import Cobot, CobotError
import tp3


class HanoiTests(unittest.TestCase):
    def setUp(self):
        self.log = io.StringIO()
        redirect = contextlib.redirect_stdout(self.log)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        self.start(3)

    def start(self, n):
        self.robot = Cobot(blocks=n, real=False)
        self.addCleanup(self.robot.close)
        self.robot.ready()
        tp3.height.update(A=n, B=0, C=0)

    def check_stacks(self, expected):
        self.assertEqual(self.robot.stacks, expected)
        self.assertIsNone(self.robot.held)
        self.assertEqual(tp3.height, {k: len(v) for k, v in expected.items()})

    def test_round_trip(self):
        tp3.move(self.robot, 'A', 'B')
        self.check_stacks({'A': [3, 2], 'B': [1], 'C': []})
        tp3.move(self.robot, 'B', 'A')
        self.check_stacks({'A': [3, 2, 1], 'B': [], 'C': []})

    def test_empty_pick(self):
        with self.assertRaises(CobotError):
            tp3.pick(self.robot, 'C')
        self.check_stacks({'A': [3, 2, 1], 'B': [], 'C': []})

    def test_base_case_and_counts(self):
        for n in range(4):
            with self.subTest(n=n):
                self.start(n)
                self.log.seek(0)
                self.log.truncate()
                tp3.hanoi(self.robot, n, 'A', 'C', 'B')
                self.check_stacks({'A': [], 'B': [], 'C': list(range(n, 0, -1))})
                self.assertEqual(self.log.getvalue().count('release block'), 2**n-1)
                self.assertEqual(self.log.getvalue().count('grab    block'), 2**n-1)

    def test_rejected_release(self):
        tp3.move(self.robot, 'A', 'B')
        tp3.pick(self.robot, 'A')
        with self.assertRaises(CobotError):
            tp3.place(self.robot, 'B')  # Block 2 cannot rest on block 1.
        self.assertEqual(tp3.height, {'A': 1, 'B': 1, 'C': 0})
        self.assertEqual(self.robot.held, 2)


if __name__ == '__main__':
    unittest.main()
