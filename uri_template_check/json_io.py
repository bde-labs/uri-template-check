"""Bounded, strict JSON input."""
import json
from .template import Number


class InputError(Exception):
    pass


def loads_strict(data):
    if len(data) > 1048576:
        raise InputError('too-large')
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise InputError('not-utf8')
    depth = 0
    in_string = False
    escaped = False
    for c in text:
        if in_string:
            if escaped:
                escaped = False
            elif c == '\\':
                escaped = True
            elif c == '"':
                in_string = False
        elif c == '"':
            in_string = True
        elif c in '[{':
            depth += 1
            if depth > 32:
                raise InputError('too-deep')
        elif c in ']}':
            depth -= 1
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise InputError('duplicate-key')
            result[k] = v
        return result
    def number(token):
        if len(token) > 64:
            raise InputError('number-too-long')
        return Number(token)
    def constant(token):
        raise InputError('bad-constant')
    try:
        return json.loads(text, object_pairs_hook=pairs, parse_int=number,
                          parse_float=number, parse_constant=constant)
    except RecursionError:
        raise InputError('too-deep')
    except ValueError:
        raise InputError('bad-json')


def load_json(path):
    try:
        with open(path, 'rb') as stream:
            data = stream.read(1048577)
    except (OSError, ValueError):
        raise InputError('unreadable')
    return loads_strict(data)


def _string_ok(s):
    return not any(0xd800 <= ord(c) <= 0xdfff for c in s)


def _scalar_ok(v):
    return v is None or isinstance(v, Number) or isinstance(v, str) and _string_ok(v)


def check_variables(obj):
    if not isinstance(obj, dict):
        raise InputError('vars-not-object')
    for key, value in obj.items():
        valid = _scalar_ok(value)
        if isinstance(value, list):
            valid = all(_scalar_ok(v) for v in value)
        elif isinstance(value, dict):
            valid = all(isinstance(k, str) and _string_ok(k) and _scalar_ok(v)
                        for k, v in value.items())
        if not valid:
            raise InputError('bad-variable-value ' + json.dumps(key, ensure_ascii=True))
    return obj
