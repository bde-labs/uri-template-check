import hashlib
import json
from pathlib import Path
import unittest
from uri_template_check import json_io, template

ROOT = Path(__file__).resolve().parent
FILES = ['spec-examples.json', 'extended-tests.json', 'negative-tests.json']
BYTE = ['b6e8adf7112e43691610f2ce490945bcb3999a93e92e226534e7910a3f71be3d', 'a353973ad54daca16c8433d7e20a1428bcd168c2d0a5b77f9fd4f4f40988c6d0', '12ac80b1d9ef401dcfd168edd08738af791dc475e3fd9ceaa5945f71f42d1db6']
DATA = ['dbe922608d0da57e9048a408a264e926f7a896d934c4e896fc5241fa295c8fc6', '426bd0d33e581e4699f0ea0c6d9583994228d247d1ae71764e1e0b1089891237', '77e6267f1438c19946e0549c57ee1002d03b65440be6cdebcc05a99cf52dc103']

class UpstreamTests(unittest.TestCase):
    def test_vendored_bytes_sha256(self):
        for name, digest in zip(FILES, BYTE):
            self.assertEqual(hashlib.sha256((ROOT / 'upstream' / name).read_bytes()).hexdigest(), digest)

    def test_vendored_data_sha256(self):
        for name, digest in zip(FILES, DATA):
            data = json.loads((ROOT / 'upstream' / name).read_text())
            canonical = json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()
            self.assertEqual(hashlib.sha256(canonical).hexdigest(), digest)

    def test_upstream_case_counts(self):
        for name, counts in zip(FILES, ([3, 4, 16, 41], [13, 2, 6, 5, 4, 12, 8, 3], [36])):
            data = json.loads((ROOT / 'upstream' / name).read_text())
            self.assertEqual([len(group['testcases']) for group in data.values()], counts)

    def cases(self, name, negative=False):
        data = json_io.load_json(ROOT / 'upstream' / name)
        for group in data.values():
            variables = json_io.check_variables(group['variables'])
            for source, expected in group['testcases']:
                with self.subTest(source=source):
                    result, errors = template.expand(source, variables)
                    if negative:
                        self.assertTrue(errors)
                    else:
                        self.assertEqual(errors, [])
                        self.assertIn(result, expected if isinstance(expected, list) else [expected])

    def test_spec_examples_pass(self):
        self.cases(FILES[0])

    def test_extended_tests_pass(self):
        self.cases(FILES[1])

    def test_negative_tests_fail(self):
        self.cases(FILES[2], True)

    def test_upstream_notice_files(self):
        license_text = (ROOT / 'upstream' / 'APACHE-2.0-uritemplate-test.txt').read_text()
        for text in ['Licensed under the Apache License, Version 2.0', 'http://www.apache.org/licenses/LICENSE-2.0', 'Copyright 2011- The Authors']:
            self.assertIn(text, license_text)
        notice = (ROOT / 'upstream' / 'NOTICE.txt').read_text()
        self.assertIn('4171dac22aa67fc710b3f6df308a50bd08552986', notice)
        self.assertIn('uritemplate-test', notice)
