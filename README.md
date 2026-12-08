# uri-template-check

URI templates and saved MCP resource lists need a reliable offline check before use.

[![Checks](https://github.com/bde-labs/uri-template-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/uri-template-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/uri-template-check uri-template-check mcp samples/mcp-findings.json
pipx install git+https://github.com/bde-labs/uri-template-check
python3 -B -m uri_template_check mcp samples/mcp-findings.json
```

```text
[0] name="project-files" uriTemplate="file:///{+path}" valid level=2 variables=path
[0] warning file-reserved-expansion
[1] name="repo-file" uriTemplate="repo://{owner}/{name:0}" invalid
[1] error bad-prefix at 20
[2] name=- uriTemplate="docs://{section}/{page}" valid level=1 variables=section,page
[2] error missing-name
[3] name="data-notes" uriTemplate="file:///data/{user}/notes" valid level=1 variables=user
[4] name="numeric" uriTemplate=- invalid
[4] error bad-uri-template-type
summary: templates=5 valid=3 errors=3 warnings=1
```

## What it checks

The parser reports grammar errors with offsets, syntax levels, and variable names. The expander follows RFC 6570 Appendix A. The MCP auditor reports entry errors and warns about `file-reserved-expansion`. Exit codes are 0 for clean results or warnings, 1 for template or entry errors, and 2 for input or usage errors.

## Scope and non-goals

There is no `match()`, connection to live servers, or RFC 3986 normalization. Level is syntax-only. The literal apostrophe is accepted because the uritemplate-test suite requires it; a literal space is an error. Lists and objects containing only null values count as undefined. The tool does not judge which level an MCP server may use.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.

The Apache-2.0 uritemplate-test suite is vendored under `tests/upstream/`.
