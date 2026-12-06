import unittest
from uri_template_check import json_io, mcp

class McpTests(unittest.TestCase):
    def test_shape_table(self):
        for obj in [{'resourceTemplates': []}, {'result': {'resourceTemplates': []}}]:
            self.assertEqual(mcp.report(obj)['summary'], {'templates': 0, 'valid': 0, 'errors': 0, 'warnings': 0})
        for obj in [{'error': {}}, {'result': []}, {'resourceTemplates': {}}, [], 'x', {'result': {'resourceTemplates': 'x'}}]:
            with self.assertRaises(json_io.InputError) as ctx:
                mcp.report(obj)
            self.assertEqual(str(ctx.exception), 'not-templates-list')

    def test_entry_table(self):
        entries = [1, 'x', None, {'name': 'a'}, {'name': 5, 'uriTemplate': '{a}'}, {'name': 'b', 'uriTemplate': 'a' * 8193}, {'name': 'c', 'uriTemplate': 'a' * 8192}, {'name': 'd\n', 'uriTemplate': '{a}\n'}, {'name': True, 'uriTemplate': None}, {'uriTemplate': '{}'}]
        result = mcp.report({'resourceTemplates': entries})
        expected = [(False, [('error', 'entry-not-object', None)])] * 3 + [(False, [('error', 'missing-uri-template', None)]), (True, [('error', 'bad-name-type', None)]), (False, [('error', 'template-too-long', None)]), (True, []), (False, [('error', 'bad-literal', 3)]), (False, [('error', 'bad-name-type', None), ('error', 'bad-uri-template-type', None)]), (False, [('error', 'missing-name', None), ('error', 'empty-expression', 0)])]
        for entry, (valid, findings) in zip(result['templates'], expected):
            self.assertEqual(entry['valid'], valid)
            self.assertEqual([(f['severity'], f['code'], f['offset']) for f in entry['findings']], findings)
        self.assertEqual(result['summary'], {'templates': 10, 'valid': 2, 'errors': 11, 'warnings': 0})

    def test_file_warning_table(self):
        cases = [('file:///{+path}', 'file-reserved-expansion'), ('FILE:///{#x}', 'file-reserved-expansion'), ('file:///{path}', None), ('file:///{/path*}', None), ('file:{+x}', 'file-reserved-expansion'), ('notfile:///{+x}', None), ('{+scheme}:///x', None), ('file:///{+path:0}', 'bad-prefix'), ('File://host/{x}{#f}', 'file-reserved-expansion'), ('file/{+x}', None), ('1file:{+x}', None)]
        for source, code in cases:
            findings = mcp.report({'resourceTemplates': [{'name': 'n', 'uriTemplate': source}]})['templates'][0]['findings']
            self.assertEqual([f['code'] for f in findings], [code] if code else [])
            if code == 'bad-prefix':
                self.assertEqual(findings[0]['offset'], 14)
