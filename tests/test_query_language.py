import unittest
from query_language import plan_query


class QueryTests(unittest.TestCase):
    def test_equivalent_arm_wording(self):
        for text in ('lifting hands up', 'raising arms', 'someone raising their hands', 'Lifting arms upwards'):
            self.assertEqual(plan_query(text).canonical, 'a person raising their arms')

    def test_preserve_qualifiers_and_unrecognised_descriptions(self):
        for text in ('not lifting hands up', 'raising left hand', 'lifting a charger',
                     'lifting hands while sitting', 'dropping plates', 'holding arms above head'):
            self.assertEqual(plan_query(text).canonical, text)

    def test_state_not_conflated_with_action(self):
        plan = plan_query('lifting hands up')
        self.assertNotIn('holding', plan.canonical)
        self.assertIn('holding', plan.related[0])
        self.assertNotIn('overhead', plan.canonical)
        self.assertIn('overhead', plan_query('raising arms overhead').canonical)

    def test_empty(self):
        with self.assertRaises(ValueError):
            plan_query('  ')

    def test_slap_grammar_keeps_contact_as_related_not_equivalent(self):
        for text in ('slaps','slaps someone','someone slapping another person'):
            plan=plan_query(text)
            self.assertEqual(plan.canonical,'a person slapping another person')
            self.assertIn('touching',plan.related[0])
            self.assertNotIn('touching',plan.canonical)
        self.assertTrue(plan_query('slapping someone in the face').canonical.endswith('in the face'))
        for text in ('not slapping someone','slaps someone on the back','slapping with the left hand'):
            self.assertEqual(plan_query(text).canonical,text)

    def test_singular_hand_stays_singular(self):
        self.assertEqual(plan_query('lifting hand up').canonical, 'a person raising their arm')


if __name__ == '__main__':
    unittest.main()
