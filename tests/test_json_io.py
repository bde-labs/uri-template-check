import unittest
from pathlib import Path
from uri_template_check import json_io

class JsonTests(unittest.TestCase):
    def test_loader_table(self):
        cases = [(b'[' * 32 + b']' * 32, 'ok'), (b'[' * 33 + b']' * 33, 'too-deep'), (b'"' + b'{' * 40 + b'"', 'ok'), (b'{"a":1,"a":2}', 'duplicate-key'), (b'NaN', 'bad-constant'), (b'Infinity', 'bad-constant'), (b'-Infinity', 'bad-constant'), (b'{"a":' + b'9' * 64 + b'}', 'ok'), (b'{"a":' + b'9' * 65 + b'}', 'number-too-long'), (b'{"a":1.' + b'5' * 63 + b'}', 'number-too-long'), (b'\xff', 'not-utf8'), (b'\xef\xbb\xbf{}', 'bad-json'), (b'{', 'bad-json'), (b'', 'bad-json'), (b'"' + b'a' * 1048574 + b'"', 'ok'), (b'"' + b'a' * 1048575 + b'"', 'too-large')]
        for data, expected in cases:
            with self.subTest(expected=expected, length=len(data)):
                if expected == 'ok':
                    json_io.loads_strict(data)
                else:
                    with self.assertRaises(json_io.InputError) as ctx:
                        json_io.loads_strict(data)
                    self.assertEqual(str(ctx.exception), expected)

    def test_variables_table(self):
        cases = [(b'{"a":true}', 'bad-variable-value "a"'), (b'{"a":false}', 'bad-variable-value "a"'), (b'{"a":[["x"]]}', 'bad-variable-value "a"'), (b'{"a":[{"k":"v"}]}', 'bad-variable-value "a"'), (b'{"a":{"k":["v"]}}', 'bad-variable-value "a"'), (b'{"a":{"k":{"j":"v"}}}', 'bad-variable-value "a"'), (b'{"a":"\\ud800"}', 'bad-variable-value "a"'), (b'{"a":{"\\udfff":"v"}}', 'bad-variable-value "a"'), (b'{"a":["\\ud800"]}', 'bad-variable-value "a"'), (b'[]', 'vars-not-object'), (b'"x"', 'vars-not-object'), (b'{"s":"x","n":1,"z":null,"l":["a",2,null],"o":{"k":"v","m":3,"z":null}}', 'ok')]
        for data, expected in cases:
            if expected == 'ok':
                json_io.check_variables(json_io.loads_strict(data))
            else:
                with self.assertRaises(json_io.InputError) as ctx:
                    json_io.check_variables(json_io.loads_strict(data))
                self.assertEqual(str(ctx.exception), expected)

    def test_unreadable_path(self):
        with self.assertRaises(json_io.InputError) as ctx:
            json_io.load_json(Path(__file__).resolve().parent / 'missing-file')
        self.assertEqual(str(ctx.exception), 'unreadable')
