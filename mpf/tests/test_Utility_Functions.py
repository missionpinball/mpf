import unittest
from mpf.core.utility_functions import Util


class TestUtil(unittest.TestCase):

    def test_string_to_ms(self):
        # Base Units
        self.assertEqual(Util.string_to_ms('1d'), 86400000)
        self.assertEqual(Util.string_to_ms('1h'), 3600000)
        self.assertEqual(Util.string_to_ms('1m'), 60000)
        self.assertEqual(Util.string_to_ms('1s'), 1000)
        self.assertEqual(Util.string_to_ms('1ms'), 1)

        # Quirky Units
        self.assertEqual(Util.string_to_ms('200msec'), 200)
        self.assertEqual(Util.string_to_ms('200Msec'), 200)
        self.assertEqual(Util.string_to_ms('2sec'), 2000)
        self.assertEqual(Util.string_to_ms('2Sec'), 2000)
        self.assertEqual(Util.string_to_ms('1.5S'), 1500)
        self.assertEqual(Util.string_to_ms('100.0ms'), 100)

        # Unitless int/floats as strings
        self.assertEqual(Util.string_to_ms('200'), 200)
        self.assertEqual(Util.string_to_ms('100.0'), 100)

        # Actual int/float
        self.assertEqual(Util.string_to_ms(500), 500)
        self.assertEqual(Util.string_to_ms(1.5), 1)

        # Strings implying zero
        self.assertEqual(Util.string_to_ms('None'), 0)
        self.assertEqual(Util.string_to_ms('NONE'), 0)

        # T/F/N native behavior
        self.assertEqual(Util.string_to_ms(True), 1)
        self.assertEqual(Util.string_to_ms(False), 0)
        self.assertEqual(Util.string_to_ms(None), 0)

        # Whitespace handling
        self.assertEqual(Util.string_to_ms('  500ms  '), 500)
        self.assertEqual(Util.string_to_ms('2s '), 2000)

    def test_string_to_ms_unhandled(self):
        with self.assertRaises(ValueError):
            Util.string_to_ms('')

        with self.assertRaises(ValueError):
            Util.string_to_ms('no')

        with self.assertRaises(ValueError):
            Util.string_to_ms('pinball')

        with self.assertRaises(ValueError):
            Util.string_to_ms('True')

        with self.assertRaises(ValueError):
            Util.string_to_ms('200mss')

        with self.assertRaises(ValueError):
            Util.string_to_ms('2s 1s')

    def test_keys_to_lower(self):
        inner_dict = dict(key1=1, Key2=2)
        outer_dict = dict(key3=1, Key4=2, Key5=inner_dict)

        # Test that keys become lower, including in nested dicts
        self.assertIn('Key2', inner_dict)
        self.assertIn('Key4', outer_dict)
        self.assertIn('Key5', outer_dict)
        transformed_dict = Util.keys_to_lower(outer_dict)
        self.assertIn('key4', transformed_dict)
        self.assertIn('key2', transformed_dict['key5'])

        # Test that empty non-dicts work
        transformed_dict = Util.keys_to_lower(None)
        self.assertIs(type(transformed_dict), dict)

        # Test that lists of dicts convert keys to lower
        my_list = Util.keys_to_lower([inner_dict, outer_dict])
        self.assertIn('key2', my_list[0])
        self.assertIn('key4', my_list[1])

    def test_string_to_list(self):
        my_string = '0, 1, 2, 3, 4, 5'
        result = Util.string_to_event_list(my_string)
        self.assertEqual(type(result), list)
        self.assertEqual(result[5], '5')

        my_string = ['0', '1', '2', '3', '4', '5']
        result = Util.string_to_event_list(my_string)
        self.assertEqual(type(result), list)
        self.assertEqual(result[5], '5')

        my_string = None
        result = Util.string_to_event_list(my_string)
        self.assertEqual(type(result), list)
        self.assertFalse(result)

        my_string = '0, 1, 2{not, split here}, 3, 4, 5'
        result = Util.string_to_event_list(my_string)
        self.assertEqual(type(result), list)
        self.assertEqual(result[1], '1')
        self.assertEqual(result[2], '2{not, split here}')
        self.assertEqual(result[3], '3')

    def test_list_of_lists(self):
        my_list = ['1, 2, 3, 4, 5', 'a, b, c, d, e']
        result = Util.list_of_lists(my_list)
        self.assertEqual(type(result), list)
        self.assertEqual(result[0][0], '1')
        self.assertEqual(result[1][4], 'e')

    def test_flatten_list(self):
        my_list = [0, 1, [2, 3, 4], [5, [6, 7], 8], "nine"]
        result = list(Util.flatten_list(my_list))
        self.assertEqual(type(result), list)
        self.assertEqual(len(my_list), 5)
        self.assertEqual(len(result), 10)
        self.assertEqual(result[0], 0)
        self.assertEqual(result[6], 6)
        self.assertEqual(result[9], "nine")

    def test_dict_merge(self):
        # dict + dict (top-level), scalar + scalar, list + list (combine_lists=True)
        dict_a = dict(key1='val1', key2='val2', list1=[1, 2, 3])
        dict_b = dict(key3='val3', key4='val4', list1=[4, 5, 6])

        result = Util.dict_merge(dict_a, dict_b, combine_lists=True)
        self.assertEqual(result['key1'], 'val1')
        self.assertEqual(result['key2'], 'val2')
        self.assertEqual(result['key3'], 'val3')
        self.assertEqual(result['key4'], 'val4')
        self.assertEqual(result['list1'], [1, 2, 3, 4, 5, 6])

        # dict + dict (top-level), scalar + scalar, list + list (combine_lists=False)
        result = Util.dict_merge(dict_a, dict_b, combine_lists=False)
        self.assertEqual(result['key1'], 'val1')
        self.assertEqual(result['key2'], 'val2')
        self.assertEqual(result['key3'], 'val3')
        self.assertEqual(result['key4'], 'val4')
        self.assertEqual(result['list1'], [4, 5, 6])

        # dict + dict (nested): merges recursively
        result = Util.dict_merge({'ev': {'a': 1, 'b': 2}}, {'ev': {'b': 3, 'c': 4}})
        self.assertEqual(result, {'ev': {'a': 1, 'b': 3, 'c': 4}})

        # scalar + None / dict + None / list + None: ignores None values
        result = Util.dict_merge({'a': 1, 'b': {'x': 1}, 'c': [1, 2]}, {'a': None, 'b': None, 'c': None})
        self.assertEqual(result, {'a': 1, 'b': {'x': 1}, 'c': [1, 2]})

        # list + empty list: no-ops (combine_lists=True) / replaces (combine_lists=False)
        result = Util.dict_merge({'list1': [1, 2]}, {'list1': []}, combine_lists=True)
        self.assertEqual(result, {'list1': [1, 2]})
        result = Util.dict_merge({'list1': [1, 2]}, {'list1': []}, combine_lists=False)
        self.assertEqual(result, {'list1': []})

        # list + dict: replaces without KeyError
        result = Util.dict_merge({'ev': ['a', 'b']}, {'ev': {'nested': 1}})
        self.assertEqual(result, {'ev': {'nested': 1}})

        # dict + list: replaces
        result = Util.dict_merge({'ev': {'nested': 1}}, {'ev': ['a', 'b']})
        self.assertEqual(result, {'ev': ['a', 'b']})

        # scalar + dict / dict + scalar: replaces
        result = Util.dict_merge({'ev': 'old'}, {'ev': {'nested': 1}})
        self.assertEqual(result, {'ev': {'nested': 1}})
        result = Util.dict_merge({'ev': {'nested': 1}}, {'ev': 'new'})
        self.assertEqual(result, {'ev': 'new'})

        # scalar + list / list + scalar: replaces
        result = Util.dict_merge({'ev': 'old'}, {'ev': ['a', 'b']}, combine_lists=True)
        self.assertEqual(result, {'ev': ['a', 'b']})
        result = Util.dict_merge({'ev': ['a', 'b']}, {'ev': 'new'})
        self.assertEqual(result, {'ev': 'new'})

    def test_dict_merge_directives(self):
        # dict + dict (_overwrite): replaces dict instead of merging and strips marker
        result = Util.dict_merge({'ev': {'a': 1, 'b': 2}}, {'ev': {'_overwrite': True, 'c': 3}})
        self.assertEqual(result, {'ev': {'c': 3}})

        # missing key + dict (_overwrite): strips marker on new key
        result = Util.dict_merge({}, {'ev': {'_overwrite': True, 'c': 3}})
        self.assertEqual(result, {'ev': {'c': 3}})

        # dict + dict (_delete): removes key (no-ops if missing)
        result = Util.dict_merge({'ev': {'a': 1}, 'keep': 2}, {'ev': {'_delete': True}, 'missing': {'_delete': True}})
        self.assertEqual(result, {'keep': 2})

        # list + list (_overwrite=True, combine_lists=True): replaces existing list
        result = Util.dict_merge({'list1': [1, 2]}, {'list1': [{'_overwrite': True}, 3, 4]}, combine_lists=True)
        self.assertEqual(result, {'list1': [3, 4]})

        # list + list (_overwrite=True, combine_lists=False): strips marker and replaces
        result = Util.dict_merge({'list1': [1, 2]}, {'list1': [{'_overwrite': True}, 3, 4]}, combine_lists=False)
        self.assertEqual(result, {'list1': [3, 4]})

        # list + list (_overwrite=True only): replaces with empty list
        result = Util.dict_merge({'list1': [1, 2]}, {'list1': [{'_overwrite': True}]})
        self.assertEqual(result, {'list1': []})

        # missing key + list (_overwrite=True): strips marker on new key
        result = Util.dict_merge({}, {'list1': [{'_overwrite': True}, 3, 4]})
        self.assertEqual(result, {'list1': [3, 4]})

        # list + list (_overwrite key presence, e.g. YAML null): strips marker and replaces
        result = Util.dict_merge({'list1': [1, 2]}, {'list1': [{'_overwrite': None}, 3, 4]})
        self.assertEqual(result, {'list1': [3, 4]})

    def test_hex_to_string_list(self):
        result = Util.hex_string_to_list('00ff88')
        self.assertEqual(result, [0, 255, 136])

        result = Util.hex_string_to_list('00FF88')
        self.assertEqual(result, [0, 255, 136])

        result = Util.hex_string_to_list('00ff88aa')
        self.assertEqual(result, [0, 255, 136])

        result = Util.hex_string_to_list('00ff88', 4)
        self.assertEqual(result, [0, 0, 255, 136])

        self.assertRaises(ValueError, Util.hex_string_to_list, 'g0')

    def test_hex_string_to_int(self):
        result = Util.hex_string_to_int('ff')
        self.assertEqual(result, 255)

        result = Util.hex_string_to_int('ff', maxvalue=128)
        self.assertEqual(result, 128)

    def test_event_config_to_dict(self):
        config = dict()
        config['test_events_1'] = dict()
        config['test_events_1']['event1'] = '1s'
        config['test_events_1']['event2'] = '100ms'
        config['test_events_2'] = dict()
        config['test_events_2']['event3'] = '1s'
        config['test_events_2']['event4'] = '100ms'
        results = Util.event_config_to_dict(config)
        self.assertEqual(results['test_events_1']['event1'], '1s')

        # should config string to dict with vals of 0
        config = 'event1, event2'
        results = Util.event_config_to_dict(config)
        self.assertEqual(results['event1'], 0)

        # should config list to dict with vals of 0
        config = ['event1', 'event2']
        results = Util.event_config_to_dict(config)
        self.assertEqual(results['event1'], 0)

    def test_int_to_hex_string(self):
        result = Util.int_to_hex_string(255)
        self.assertEqual(result, 'FF')

        self.assertRaises(ValueError, Util.int_to_hex_string, 256)

    def test_pwm8_to_hex_string(self):
        self.assertEqual(Util.pwm8_to_hex_string(0), '00')
        self.assertEqual(Util.pwm8_to_hex_string(4), 'AA')
        self.assertRaises(ValueError, Util.pwm8_to_hex_string, 9)

    def test_pwm32_to_hex_string(self):
        self.assertEqual(Util.pwm32_to_hex_string(0), '00000000')
        self.assertEqual(Util.pwm32_to_hex_string(4), '02020202')
        self.assertRaises(ValueError, Util.pwm32_to_hex_string, 33)

    def test_pwm8_to_int(self):
        self.assertEqual(Util.pwm8_to_int(0), 0)
        self.assertEqual(Util.pwm8_to_int(4), 170)
        self.assertRaises(ValueError, Util.pwm8_to_int, 9)

    def test_pwm32_to_int(self):
        self.assertEqual(Util.pwm32_to_int(0), 0)
        self.assertEqual(Util.pwm32_to_int(4), 33686018)
        self.assertRaises(ValueError, Util.pwm32_to_int, 33)

    def test_power_to_on_off(self):
        self.assertEqual(Util.power_to_on_off(0), (0, 0))
        self.assertEqual(Util.power_to_on_off(0.1), (1, 9))
        self.assertEqual(Util.power_to_on_off(0.15), (3, 17))
        self.assertEqual(Util.power_to_on_off(0.5), (1, 1))
        self.assertEqual(Util.power_to_on_off(1), (1, 0))
        self.assertRaises(ValueError, Util.power_to_on_off, 9)

    def test_normalize_hex_string(self):
        result = Util.normalize_hex_string('ff00', 4)
        self.assertEqual(result, 'FF00')

        result = Util.normalize_hex_string('ff00', 6)
        self.assertEqual(result, '00FF00')

        result = Util.normalize_hex_string('c')
        self.assertEqual(result, '0C')

        result = Util.normalize_hex_string('4')
        self.assertEqual(result, '04')

    def test_bin_str_to_hex_str(self):
        result = Util.bin_str_to_hex_str('1111', 2)
        self.assertEqual(result, '0F')

    def test_is_hex_string(self):
        self.assertTrue(Util.is_hex_string('ff1234'))
        self.assertTrue(Util.is_hex_string('123456'))
        self.assertTrue(Util.is_hex_string('aabb00'))
        self.assertFalse(Util.is_hex_string('ffaagg'))
        self.assertFalse(Util.is_hex_string('hello'))
        self.assertFalse(Util.is_hex_string([1, 2, 3]))

    def test_get_from_dict(self):
        a = dict()
        a['b'] = dict()
        a['b']['c'] = dict()
        a['b']['c']['d'] = 1

        self.assertEqual(Util.get_from_dict(a, ['b', 'c', 'd']), 1)

    def test_set_in_dict(self):
        a = dict()
        a['b'] = dict()
        a['b']['c'] = dict()

        Util.set_in_dict(a, ['b', 'c'], 1)
        self.assertEqual(a['b']['c'], 1)

    def test_power_of_2(self):
        self.assertTrue(Util.is_power2(2))
        self.assertTrue(Util.is_power2(256))
        self.assertFalse(Util.is_power2(3))
        self.assertFalse(Util.is_power2(222))

    def test_bit_functions(self):
        self.assertEqual(Util.set_bit('00', 0), '01')
        self.assertEqual(Util.set_bit('02', 2), '06')
        self.assertEqual(Util.clear_bit('91', 4), '81')
        self.assertEqual(Util.clear_bit('81', 3), '81')  # no change
        self.assertEqual(Util.check_bit('01', 0), True)
        self.assertEqual(Util.check_bit('91', 5), False)
