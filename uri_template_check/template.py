"""Parse and expand RFC 6570 URI templates."""
import re
import string


class Number:
    def __init__(self, text):
        self.text = text


_HEX = set(string.hexdigits)
_LITERAL = set(string.ascii_letters + string.digits + "!#$&'()*+,-./:;=?@[]_~")
_UNRESERVED = set(string.ascii_letters + string.digits + '-._~')
_RESERVED = set(":/?#[]@!$&'()*+,;=")


def _pct(s, i):
    return i + 2 < len(s) and s[i] == '%' and s[i + 1] in _HEX and s[i + 2] in _HEX


def _unicode_literal(c):
    n = ord(c)
    return (0xa0 <= n <= 0xd7ff or 0xe000 <= n <= 0xfdcf or
            0xfdf0 <= n <= 0xffef or
            0x10000 <= n <= 0x10ffff and n & 0xffff <= 0xfffd and
            (n >> 16 != 14 or n >= 0xe1000))


def _varname_error(name, start):
    i = 0
    need = True
    while i < len(name):
        c = name[i]
        if c in string.ascii_letters + string.digits + '_':
            i += 1
            need = False
        elif c == '%' and _pct(name, i):
            i += 3
            need = False
        elif c == '.' and not need:
            i += 1
            need = True
        else:
            return start + i
    return start + i if need else None


def _expression(text, start):
    body = text[1:-1]
    if not body:
        return None, ('empty-expression', start)
    if body[0] in '=,!@|':
        return None, ('reserved-operator', start + 1)
    op = body[0] if body[0] in '+#./;?&' else ''
    segments = body[len(op):].split(',')
    specs = []
    pos = start + 1 + len(op)
    for seg in segments:
        colon = seg.find(':')
        explode = colon < 0 and seg.endswith('*')
        name = seg[:colon] if colon >= 0 else seg[:-1] if explode else seg
        bad = _varname_error(name, pos)
        if bad is not None:
            return None, ('bad-varname', bad)
        prefix = None
        if colon >= 0:
            suffix = seg[colon + 1:]
            if not re.fullmatch(r'[1-9][0-9]{0,3}', suffix):
                return None, ('bad-prefix', pos + colon)
            prefix = int(suffix)
        specs.append((name, prefix, explode, pos + colon if colon >= 0 else None))
        pos += len(seg) + 1
    return (op, specs), None


def parse(template):
    parts, errors = [], []
    i = 0
    while i < len(template):
        c = template[i]
        if c == '{':
            end = template.find('}', i + 1)
            if end < 0:
                errors.append(('unclosed-expression', i))
                parts.append(('raw', template[i:]))
                break
            raw = template[i:end + 1]
            expr, error = _expression(raw, i)
            if error:
                errors.append(error)
                parts.append(('raw', raw))
            else:
                parts.append(('expr', raw, expr))
            i = end + 1
        elif c == '%' and _pct(template, i):
            parts.append(('literal', template[i:i + 3]))
            i += 3
        elif c in _LITERAL:
            parts.append(('literal', c))
            i += 1
        elif ord(c) >= 128 and _unicode_literal(c):
            parts.append(('literal', ''.join('%%%02X' % b for b in c.encode('utf-8'))))
            i += 1
        else:
            errors.append(('bad-literal', i))
            parts.append(('raw', template[i:]))
            break
    return parts, errors


def level(parts):
    result = 1
    for part in parts:
        if part[0] != 'expr':
            continue
        op, specs = part[2]
        if any(prefix is not None or explode for _, prefix, explode, _ in specs):
            result = max(result, 4)
        elif len(specs) > 1 or op in ('.', '/', ';', '?', '&'):
            result = max(result, 3)
        elif op in ('+', '#'):
            result = max(result, 2)
    return result


def variable_names(parts):
    names = []
    for part in parts:
        if part[0] == 'expr':
            for name, _, _, _ in part[2][1]:
                if name not in names:
                    names.append(name)
    return names


def _encode(value, reserved):
    result = []
    i = 0
    while i < len(value):
        c = value[i]
        if c in _UNRESERVED or reserved and c in _RESERVED:
            result.append(c)
        elif reserved and c == '%' and _pct(value, i):
            result.append(value[i:i + 3])
            i += 2
        else:
            result.extend('%%%02X' % b for b in c.encode('utf-8'))
        i += 1
    return ''.join(result)


def _defined(value):
    if value is None:
        return False
    if isinstance(value, list):
        return any(v is not None for v in value)
    if isinstance(value, dict):
        return any(v is not None for v in value.values())
    return True


def _text(value):
    return value.text if isinstance(value, Number) else str(value)


def _expand_expr(expr, variables):
    op, specs = expr
    first, sep, named, ifempty, reserved = {
        '': ('', ',', False, '', False), '+': ('', ',', False, '', True),
        '#': ('#', ',', False, '', True), '.': ('.', '.', False, '', False),
        '/': ('/', '/', False, '', False), ';': (';', ';', True, '', False),
        '?': ('?', '&', True, '=', False), '&': ('&', '&', True, '=', False),
    }[op]
    chunks = []
    for name, prefix, explode, offset in specs:
        value = variables.get(name)
        if not _defined(value):
            continue
        if prefix is not None and isinstance(value, (list, dict)):
            return None, ('prefix-on-composite', offset)
        def enc(v):
            return _encode(_text(v), reserved)
        def named_value(n, v):
            return n + (('=' + v) if v else ifempty)
        if isinstance(value, list):
            vals = [enc(v) for v in value if v is not None]
            if explode:
                chunks.extend(named_value(name, v) if named else v for v in vals)
            else:
                joined = ','.join(vals)
                chunks.append(named_value(name, joined) if named else joined)
        elif isinstance(value, dict):
            pairs = [(enc(k), enc(v)) for k, v in value.items() if v is not None]
            if explode:
                chunks.extend(named_value(k, v) if named else k + '=' + v for k, v in pairs)
            else:
                joined = ','.join(item for pair in pairs for item in pair)
                chunks.append(named_value(name, joined) if named else joined)
        else:
            raw = _text(value)
            encoded = _encode(raw[:prefix] if prefix is not None else raw, reserved)
            chunks.append(named_value(name, encoded) if named else encoded)
    return (first + sep.join(chunks) if chunks else ''), None


def expand(template, variables):
    parts, errors = parse(template)
    output = []
    for part in parts:
        if part[0] != 'expr':
            output.append(part[1])
        else:
            value, error = _expand_expr(part[2], variables)
            if error:
                errors.append(error)
                output.append(part[1])
            else:
                output.append(value)
    errors.sort(key=lambda item: item[1])
    return ''.join(output), errors
