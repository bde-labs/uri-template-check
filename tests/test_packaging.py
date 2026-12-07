from pathlib import Path
import re
import unittest
from .test_cli import TRANSCRIPTS

ROOT = Path(__file__).resolve().parent.parent

class PackagingTests(unittest.TestCase):
    def test_pyproject_fields(self):
        text = (ROOT / 'pyproject.toml').read_text()
        for value in ['setuptools>=77', 'setuptools.build_meta', 'name = "uri-template-check"', 'version = "0.1.0"', 'Offline RFC 6570 URI Template parser and expander that audits MCP resource templates.', 'readme = "README.md"', 'requires-python = ">=3.9"', 'license = "MIT"', 'dependencies = []', '"uri-template", "rfc6570", "mcp", "model-context-protocol", "validator", "cli"', 'uri_template_check.cli:main', 'https://github.com/bde-labs/uri-template-check', 'https://github.com/bde-labs/uri-template-check/issues', 'packages = ["uri_template_check"]']:
            self.assertIn(value, text)
        self.assertLess(len(re.search(r'description = "(.*)"', text).group(1)), 140)

    def test_readme_and_export_hygiene(self):
        readme = (ROOT / 'README.md').read_text()
        self.assertTrue(readme.startswith('# uri-template-check'))
        for value in ['https://github.com/bde-labs/uri-template-check/actions/workflows/checks.yml/badge.svg', 'uvx --from git+https://github.com/bde-labs/uri-template-check uri-template-check mcp samples/mcp-findings.json', 'pipx install git+https://github.com/bde-labs/uri-template-check', 'python3 -B -m uri_template_check mcp samples/mcp-findings.json', TRANSCRIPTS[2][1]]:
            self.assertIn(value, readme)
        for path in ROOT.rglob('*'):
            if '.git' in path.relative_to(ROOT).parts:
                continue
            if path.is_file():
                data = path.read_bytes()
                self.assertTrue(all(c == 10 or 32 <= c <= 126 for c in data), str(path))
                self.assertIsNone(re.search(rb'(?<![A-Za-z0-9_])#[0-9]', data), str(path))
                self.assertIsNone(re.search(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', data), str(path))
        self.assertFalse(any(p.name.lower().startswith('license') for p in ROOT.iterdir()))
