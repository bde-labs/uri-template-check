import contextlib
import io
from pathlib import Path
import unittest
from uri_template_check import cli

TRANSCRIPTS = [(['mcp', 'samples/mcp-clean.json'], '[0] name="note" uriTemplate="notes://{folder}/{id}" valid level=1 variables=folder,id\n[1] name="forecast" uriTemplate="weather://forecast/{city}{?units,days}" valid level=3 variables=city,units,days\nsummary: templates=2 valid=2 errors=0 warnings=0\n', 0), (['mcp', 'samples/mcp-warning.json'], '[0] name="project-files" uriTemplate="file:///{+path}" valid level=2 variables=path\n[0] warning file-reserved-expansion\nsummary: templates=1 valid=1 errors=0 warnings=1\n', 0), (['mcp', 'samples/mcp-findings.json'], '[0] name="project-files" uriTemplate="file:///{+path}" valid level=2 variables=path\n[0] warning file-reserved-expansion\n[1] name="repo-file" uriTemplate="repo://{owner}/{name:0}" invalid\n[1] error bad-prefix at 20\n[2] name=- uriTemplate="docs://{section}/{page}" valid level=1 variables=section,page\n[2] error missing-name\n[3] name="data-notes" uriTemplate="file:///data/{user}/notes" valid level=1 variables=user\n[4] name="numeric" uriTemplate=- invalid\n[4] error bad-uri-template-type\nsummary: templates=5 valid=3 errors=3 warnings=1\n', 1), (['mcp', 'samples/mcp-findings.json', '--json'], '{"templates": [{"index": 0, "name": "project-files", "uriTemplate": "file:///{+path}", "valid": true, "level": 2, "variables": ["path"], "findings": [{"severity": "warning", "code": "file-reserved-expansion", "offset": null}]}, {"index": 1, "name": "repo-file", "uriTemplate": "repo://{owner}/{name:0}", "valid": false, "level": null, "variables": [], "findings": [{"severity": "error", "code": "bad-prefix", "offset": 20}]}, {"index": 2, "name": null, "uriTemplate": "docs://{section}/{page}", "valid": true, "level": 1, "variables": ["section", "page"], "findings": [{"severity": "error", "code": "missing-name", "offset": null}]}, {"index": 3, "name": "data-notes", "uriTemplate": "file:///data/{user}/notes", "valid": true, "level": 1, "variables": ["user"], "findings": []}, {"index": 4, "name": "numeric", "uriTemplate": null, "valid": false, "level": null, "variables": [], "findings": [{"severity": "error", "code": "bad-uri-template-type", "offset": null}]}], "summary": {"templates": 5, "valid": 3, "errors": 3, "warnings": 1}}\n', 1), (['parse', '{/id*}{?fields,first_name,last.name,token}'], 'template: "{/id*}{?fields,first_name,last.name,token}"\nvalid: yes\nlevel: 4\nvariables: id, fields, first_name, last.name, token\n', 0), (['parse', 'repo://{owner}/{name:0}'], 'template: "repo://{owner}/{name:0}"\nvalid: no\nerror: bad-prefix at 20\n', 1), (['parse', '{x,y}', '--json'], '{"template": "{x,y}", "valid": true, "level": 3, "variables": ["x", "y"], "errors": []}\n', 0), (['parse', 'repo://{owner}/{name:0}', '--json'], '{"template": "repo://{owner}/{name:0}", "valid": false, "level": null, "variables": [], "errors": [{"type": "bad-prefix", "offset": 20}]}\n', 1), (['parse', '/id*}{var}'], 'template: "/id*}{var}"\nvalid: no\nerror: bad-literal at 4\n', 1), (['expand', 'resource:///{name:3}', '--vars', 'samples/vars.json'], 'resource:///abc\n', 0), (['expand', '{q}{?q}', '--vars', 'samples/vars.json'], '%21%27%28%29%2A?q=%21%27%28%29%2A\n', 0), (['expand', '{+path}', '--vars', 'samples/vars.json'], 'My%20File.txt\n', 0), (['expand', '{word}{/list*}{?keys*}', '--vars', 'samples/vars.json'], 'caf%C3%A9/red/green/blue?semi=%3B&dot=.&comma=%2C\n', 0), (['expand', '{keys:1}', '--vars', 'samples/vars.json'], 'error: prefix-on-composite at 5\npartial: "{keys:1}"\n', 1), (['expand', '{keys:1}', '--vars', 'samples/vars.json', '--json'], '{"template": "{keys:1}", "valid": false, "result": null, "partial": "{keys:1}", "errors": [{"type": "prefix-on-composite", "offset": 5}]}\n', 1), (['expand', '{name:3}', '--vars', 'samples/vars.json', '--json'], '{"template": "{name:3}", "valid": true, "result": "abc", "partial": null, "errors": []}\n', 0)]

class CliTests(unittest.TestCase):
    def call(self, argv):
        root = Path(__file__).resolve().parent.parent
        argv = [str(root / arg) if arg.startswith('samples/') else arg for arg in argv]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(argv)
        return out.getvalue(), err.getvalue(), code

    def transcripts(self, command):
        for argv, output, code in TRANSCRIPTS:
            if argv[0] == command:
                with self.subTest(argv=argv):
                    self.assertEqual(self.call(argv), (output, '', code))

    def test_mcp_transcripts(self):
        self.transcripts('mcp')

    def test_parse_transcripts(self):
        self.transcripts('parse')

    def test_expand_transcripts(self):
        self.transcripts('expand')

    def test_usage_and_input_errors(self):
        for argv, error in [([], 'usage'), (['bogus'], 'usage'), (['expand', '{x}'], 'usage'), (['parse'], 'usage'), (['expand', '{x}', '--vars', 'does-not-exist.json'], 'unreadable'), (['parse', 'a' * 8193], 'template-too-long')]:
            self.assertEqual(self.call(argv), ('', 'error: input: ' + error + '\n', 2))
        self.assertEqual(self.call(['parse', 'a' * 8192])[2], 0)

    def test_output_escaping(self):
        self.assertEqual(self.call(['parse', 'a\nb\u2028{x}']), ('template: "a\\nb\\u2028{x}"\nvalid: no\nerror: bad-literal at 1\n', '', 1))
