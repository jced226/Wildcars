"""Check repeated bench targets without changing the race's one-shot command."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from scripts.check_school_flag import main


class RecordingServo:
    def __init__(self):
        self.targets = []
        self.pin_factory = SimpleNamespace()

    @property
    def angle(self):
        return self.targets[-1] if self.targets else None

    @angle.setter
    def angle(self, value):
        self.targets.append(value)


class ServoBenchTests(unittest.TestCase):
    def test_optional_pwm_release_after_each_target(self):
        servo = RecordingServo()
        flag = Mock(servo=servo)
        with patch('scripts.check_school_flag.SchoolFlag', return_value=flag), \
             patch('sys.argv', ['check_school_flag', '--interactive', '--release-after', '1']), \
             patch('builtins.input', side_effect=['45', '120', 'q']), \
             patch('scripts.check_school_flag.sleep') as wait, \
             patch('builtins.print'):
            main()
        self.assertEqual(servo.targets, [45, 120])
        self.assertEqual(wait.call_count, 2)
        self.assertEqual(flag.stop.call_count, 2)
        flag.close.assert_called_once()

    def test_interactive_targets_share_one_open_servo(self):
        servo = RecordingServo()
        flag = Mock(servo=servo)
        with patch('scripts.check_school_flag.SchoolFlag', return_value=flag) as factory, \
             patch('sys.argv', ['check_school_flag', '--interactive']), \
             patch('builtins.input', side_effect=['45', '120', 'invalid', '999', '45', 'q']), \
             patch('builtins.print'):
            main()
        factory.assert_called_once()
        self.assertEqual(servo.targets, [45, 120, 45])
        flag.raise_flag.assert_not_called()
        flag.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
