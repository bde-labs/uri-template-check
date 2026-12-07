"""Audit a saved resource template list."""
import re
from . import template
from .json_io import InputError


def report(obj):
    if not isinstance(obj, dict):
        raise InputError('not-templates-list')
    obj = obj.get('result', obj)
    if not isinstance(obj, dict) or not isinstance(obj.get('resourceTemplates'), list):
        raise InputError('not-templates-list')
    entries = []
    summary = {'templates': 0, 'valid': 0, 'errors': 0, 'warnings': 0}
    for index, item in enumerate(obj['resourceTemplates']):
        findings = []
        name = uri = None
        valid = False
        parts = []
        def finding(severity, code, offset=None):
            findings.append({'severity': severity, 'code': code, 'offset': offset})
        if not isinstance(item, dict):
            finding('error', 'entry-not-object')
        else:
            if 'name' not in item:
                finding('error', 'missing-name')
            elif not isinstance(item['name'], str):
                finding('error', 'bad-name-type')
            else:
                name = item['name']
            if 'uriTemplate' not in item:
                finding('error', 'missing-uri-template')
            elif not isinstance(item['uriTemplate'], str):
                finding('error', 'bad-uri-template-type')
            else:
                uri = item['uriTemplate']
                if len(uri) > 8192:
                    finding('error', 'template-too-long')
                else:
                    parts, errors = template.parse(uri)
                    valid = not errors
                    for code, offset in errors:
                        finding('error', code, offset)
                    if valid and re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', uri):
                        scheme = uri.split(':', 1)[0].lower()
                        if scheme == 'file' and any(p[0] == 'expr' and p[2][0] in ('+', '#') for p in parts):
                            finding('warning', 'file-reserved-expansion')
        entries.append({'index': index, 'name': name, 'uriTemplate': uri, 'valid': valid,
                        'level': template.level(parts) if valid else None,
                        'variables': template.variable_names(parts) if valid else [], 'findings': findings})
        summary['templates'] += 1
        summary['valid'] += int(valid)
        for f in findings:
            summary['errors' if f['severity'] == 'error' else 'warnings'] += 1
    return {'templates': entries, 'summary': summary}
