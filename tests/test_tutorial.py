"""Check offline tutorial copy without importing the Kivy user interface."""
import unittest

from tutorial_content import STEP_SECONDS, TUTORIAL_STEPS, hint_for


class TutorialTests(unittest.TestCase):
    def test_walkthrough_has_seven_actions(self):
        self.assertEqual(len(TUTORIAL_STEPS), 7)
        self.assertEqual(STEP_SECONDS * len(TUTORIAL_STEPS), 24.5)

    def test_every_tool_has_a_contextual_hint(self):
        for mode in ('Floor', 'Wall', 'Door', 'Window', 'Furniture',
                     'Yard', 'Move', 'Erase', 'Pan'):
            hint = hint_for(mode, 'Oak')
            self.assertTrue(hint)
            self.assertIn(mode, hint)

    def test_hint_mentions_current_choice(self):
        self.assertIn('Marble', hint_for('Floor', 'Marble'))
        self.assertIn('Sofa', hint_for('Furniture', 'Sofa'))
        self.assertIn('Tree', hint_for('Yard', 'Tree'))

    def test_unknown_tool_has_guidance(self):
        self.assertIn('Video Guide', hint_for('Unknown'))


if __name__ == '__main__':
    unittest.main()
