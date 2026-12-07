"""Command line interface."""
import argparse
import json
import sys
from . import template, json_io, mcp


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise json_io.InputError('usage')


def _json(value):
    return json.dumps(value, ensure_ascii=True)


def main(argv=None):
    parser = Parser(add_help=False)
    sub = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    parse_cmd = sub.add_parser('parse', add_help=False)
    parse_cmd.add_argument('template')
    parse_cmd.add_argument('--json', action='store_true')
    expand_cmd = sub.add_parser('expand', add_help=False)
    expand_cmd.add_argument('template')
    expand_cmd.add_argument('--vars', required=True)
    expand_cmd.add_argument('--json', action='store_true')
    mcp_cmd = sub.add_parser('mcp', add_help=False)
    mcp_cmd.add_argument('file')
    mcp_cmd.add_argument('--json', action='store_true')
    try:
        args = parser.parse_args(argv)
        if args.command != 'mcp' and len(args.template) > 8192:
            raise json_io.InputError('template-too-long')
        if args.command == 'mcp':
            result = mcp.report(json_io.load_json(args.file))
            if args.json:
                print(_json(result))
            else:
                for entry in result['templates']:
                    i = entry['index']
                    name = _json(entry['name']) if entry['name'] is not None else '-'
                    uri = _json(entry['uriTemplate']) if entry['uriTemplate'] is not None else '-'
                    status = ('valid level=%s variables=%s' % (entry['level'], ','.join(entry['variables']) or '-')) if entry['valid'] else 'invalid'
                    print('[%s] name=%s uriTemplate=%s %s' % (i, name, uri, status))
                    for f in entry['findings']:
                        suffix = ' at %s' % f['offset'] if f['offset'] is not None else ''
                        print('[%s] %s %s%s' % (i, f['severity'], f['code'], suffix))
                s = result['summary']
                print('summary: templates=%s valid=%s errors=%s warnings=%s' % (s['templates'], s['valid'], s['errors'], s['warnings']))
            return int(result['summary']['errors'] > 0)
        if args.command == 'parse':
            parts, errors = template.parse(args.template)
            valid = not errors
            result = {'template': args.template, 'valid': valid,
                      'level': template.level(parts) if valid else None,
                      'variables': template.variable_names(parts) if valid else [],
                      'errors': [{'type': e, 'offset': o} for e, o in errors]}
            if args.json:
                print(_json(result))
            else:
                print('template: ' + _json(args.template))
                print('valid: ' + ('yes' if valid else 'no'))
                if valid:
                    print('level: %s' % result['level'])
                    print('variables: ' + (', '.join(result['variables']) or '-'))
                else:
                    for e, o in errors:
                        print('error: %s at %s' % (e, o))
            return int(not valid)
        variables = json_io.check_variables(json_io.load_json(args.vars))
        value, errors = template.expand(args.template, variables)
        valid = not errors
        if args.json:
            print(_json({'template': args.template, 'valid': valid, 'result': value if valid else None,
                         'partial': None if valid else value,
                         'errors': [{'type': e, 'offset': o} for e, o in errors]}))
        elif valid:
            print(value)
        else:
            for e, o in errors:
                print('error: %s at %s' % (e, o))
            print('partial: ' + _json(value))
        return int(not valid)
    except json_io.InputError as exc:
        print('error: input: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
