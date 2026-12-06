import random
import string
import unittest
from pathlib import Path
from uri_template_check import template, json_io

LEVELS = [['', 1, []], ['x', 1, []], ['{var}', 1, ['var']], ['{a}{b}', 1, ['a', 'b']], ['{+a}', 2, ['a']], ['{#a}', 2, ['a']], ['{a,b}', 3, ['a', 'b']], ['{+a,b}', 3, ['a', 'b']], ['{.a}', 3, ['a']], ['{/a}', 3, ['a']], ['{;a}', 3, ['a']], ['{?a}', 3, ['a']], ['{&a}', 3, ['a']], ['{a:3}', 4, ['a']], ['{a*}', 4, ['a']], ['{+a}{?b}', 3, ['a', 'b']], ['{a}{b,a}{?c,b}', 3, ['a', 'b', 'c']], ['{/id*}{?fields,first_name,last.name,token}', 4, ['id', 'fields', 'first_name', 'last.name', 'token']], ['/test{/Some%20Thing}', 3, ['Some%20Thing']]]
ENCODING = [['{var}', '%21%27%28%29%2A'], ['{?q}', '?q=%21%27%28%29%2A'], ['{+p1}', 'My%20File.txt'], ['{#p1}', '#My%20File.txt'], ['{+p2}', '50%25'], ['{+p3}', '%25zz'], ['{#p4}', '#%2f'], ['{p1}', 'My%2520File.txt'], ['{e}', '%C3%A9'], ['{+e}', '%C3%A9'], ['x%2fy{e}', 'x%2fy%C3%A9'], ['caf\xe9/{e}', 'caf%C3%A9/%C3%A9'], ['x%20y/{var}', 'x%20y/%21%27%28%29%2A'], ['{name:2}', '%E4%BD%A0%E5%A5%BD'], ['{+p1:4}', 'My%252'], ['{;var}', ';var=%21%27%28%29%2A'], ['{.p2}', '.50%25']]
UNDEFINED = [['{?n,el,ln,eo,no}', ''], ['{?es}', '?es='], ['{;es}', ';es'], ['{&es,x}', '&es=&x=1'], ['{x,n,y}', '1,2'], ['{l}', 'a,b'], ['{/l*}', '/a/b'], ['{;l*}', ';l=a;l=b'], ['{?l}', '?l=a,b'], ['{o}', 'a,1'], ['{?o*}', '?a=1'], ['{el:1}{eo:2}', ''], ['{.es}', '.']]
NUMBERS = [['{a,b,c,d,e}', '37.760,-0.0,1e3,6,1E-2'], ['{?a,c}', '?a=37.760&c=1e3'], ['{f}', '1e%2B5'], ['{+f}', '1e+5'], ['{a:3}', '37.']]
NEGATIVE = [['{/id*', [['unclosed-expression', 0]], '{/id*'], ['/id*}', [['bad-literal', 4]], '/id*}'], ['{/?id}', [['bad-varname', 2]], '{/?id}'], ['{var:prefix}', [['bad-prefix', 4]], '{var:prefix}'], ['{hello:2*}', [['bad-prefix', 6]], '{hello:2*}'], ['{??hello}', [['bad-varname', 2]], '{??hello}'], ['{!hello}', [['reserved-operator', 1]], '{!hello}'], ['{with space}', [['bad-varname', 5]], '{with space}'], ['{ leading_space}', [['bad-varname', 1]], '{ leading_space}'], ['{trailing_space }', [['bad-varname', 15]], '{trailing_space }'], ['{=path}', [['reserved-operator', 1]], '{=path}'], ['{$var}', [['bad-varname', 1]], '{$var}'], ['{|var*}', [['reserved-operator', 1]], '{|var*}'], ['{*keys?}', [['bad-varname', 1]], '{*keys?}'], ['{?empty=default,var}', [['bad-varname', 7]], '{?empty=default,var}'], ['{var}{-prefix|/-/|var}', [['bad-varname', 6]], 'value{-prefix|/-/|var}'], ['?q={searchTerms}&amp;c={example:color?}', [['bad-prefix', 31]], '?q=uri%20templates&amp;c={example:color?}'], ['x{?empty|foo=none}', [['bad-varname', 8]], 'x{?empty|foo=none}'], ['/h{#hello+}', [['bad-varname', 9]], '/h{#hello+}'], ['/h#{hello+}', [['bad-varname', 9]], '/h#{hello+}'], ['{keys:1}', [['prefix-on-composite', 5]], '{keys:1}'], ['{+keys:1}', [['prefix-on-composite', 6]], '{+keys:1}'], ['{;keys:1*}', [['bad-prefix', 6]], '{;keys:1*}'], ['?{-join|&|var,list}', [['bad-varname', 2]], '?{-join|&|var,list}'], ['/people/{~thing}', [['bad-varname', 9]], '/people/{~thing}'], ['/{default-graph-uri}', [['bad-varname', 9]], '/{default-graph-uri}'], ['/sparql{?query,default-graph-uri}', [['bad-varname', 22]], '/sparql{?query,default-graph-uri}'], ['/sparql{?query){&default-graph-uri*}', [['bad-varname', 14]], '/sparql{?query){&default-graph-uri*}'], ['/resolution{?x, y}', [['bad-varname', 15]], '/resolution{?x, y}'], ['{var:0}', [['bad-prefix', 4]], '{var:0}'], ['{var:01}', [['bad-prefix', 4]], '{var:01}'], ['{var:10000}', [['bad-prefix', 4]], '{var:10000}'], ['{var:}', [['bad-prefix', 4]], '{var:}'], ['{x.}', [['bad-varname', 3]], '{x.}'], ['{x..y}', [['bad-varname', 3]], '{x..y}'], ['{%2x}', [['bad-varname', 1]], '{%2x}']]
EXTRA = [['{}', [['empty-expression', 0]], '{}'], ['{a', [['unclosed-expression', 0]], '{a'], ['x{+}', [['bad-varname', 3]], 'x{+}'], ['{,a}', [['reserved-operator', 1]], '{,a}'], ['{a,}', [['bad-varname', 3]], '{a,}'], ['{a{b}', [['bad-varname', 2]], '{a{b}'], ['a b/{var}', [['bad-literal', 1]], 'a b/{var}'], ['50%/{x}', [['bad-literal', 2]], '50%/{x}'], ['%zz{x}', [['bad-literal', 0]], '%zz{x}'], ['{x}<{y}>', [['bad-literal', 3]], '1<{y}>'], ['{a}{}{b', [['empty-expression', 3], ['unclosed-expression', 5]], '{}{b'], ['x{var}{abc', [['unclosed-expression', 6]], 'xvalue{abc'], ['a\nb\u2028{x}', [['bad-literal', 1]], 'a\nb\u2028{x}'], ['{keys*?}', [['bad-varname', 5]], '{keys*?}'], ['{a*b}', [['bad-varname', 2]], '{a*b}'], ['{x,keys:1}', [['prefix-on-composite', 7]], '{x,keys:1}'], ['{el:1}{x}', [], '1'], ['{a b,c d}', [['bad-varname', 2]], '{a b,c d}'], ['/id*}{var}', [['bad-literal', 4]], '/id*}{var}'], ['x}{var}', [['bad-literal', 1]], 'x}{var}'], ['{var:9999}', [], 'value'], ['{name:3}', [], ''], ['{x}"', [['bad-literal', 3]], '1"'], ['{x}\\', [['bad-literal', 3]], '1\\'], ['{x}^', [['bad-literal', 3]], '1^'], ['{x}`', [['bad-literal', 3]], '1`'], ['{x}|', [['bad-literal', 3]], '1|']]
UNICODE = [['U+00A0', '%C2%A0'], ['U+0080', None], ['U+009F', None], ['U+D7FF', '%ED%9F%BF'], ['U+E000', '%EE%80%80'], ['U+F8FF', '%EF%A3%BF'], ['U+F900', '%EF%A4%80'], ['U+FDCF', '%EF%B7%8F'], ['U+FDD0', None], ['U+FDEF', None], ['U+FDF0', '%EF%B7%B0'], ['U+FFEF', '%EF%BF%AF'], ['U+FFF0', None], ['U+FFFE', None], ['U+1D11E', '%F0%9D%84%9E'], ['U+1FFFD', '%F0%9F%BF%BD'], ['U+1FFFE', None], ['U+E0000', None], ['U+E1000', '%F3%A1%80%80'], ['U+EFFFD', '%F3%AF%BF%BD'], ['U+F0000', '%F3%B0%80%80'], ['U+FFFFD', '%F3%BF%BF%BD'], ['U+FFFFE', None], ['U+100000', '%F4%80%80%80'], ['U+10FFFD', '%F4%8F%BF%BD'], ['U+10FFFE', None], ['U+D800', None], ['U+DFFF', None]]

class TemplateTests(unittest.TestCase):
    def check_rows(self, rows, variables):
        for source, errors, result in rows:
            with self.subTest(source=source):
                actual, found = template.expand(source, variables)
                self.assertEqual(found, [tuple(e) for e in errors])
                self.assertEqual(actual, result)

    def test_negative_error_table(self):
        path = Path(__file__).resolve().parent / 'upstream' / 'negative-tests.json'
        data = json_io.load_json(path)
        self.check_rows(NEGATIVE, next(iter(data.values()))['variables'])

    def test_extra_error_table(self):
        self.check_rows(EXTRA, {'var': 'value', 'x': '1', 'keys': {'a': 'b'}, 'el': []})

    def test_ascii_literal_allowlist(self):
        allowed = set(string.ascii_letters + string.digits + "!#$&'()*+,-./:;=?@[]_~")
        for n in range(128):
            c = chr(n)
            _, errors = template.parse(c)
            self.assertEqual(errors, [] if c in allowed else [('unclosed-expression' if c == '{' else 'bad-literal', 0)])

    def test_non_ascii_literals(self):
        for code, expected in UNICODE:
            source = chr(int(code[2:], 16))
            result, errors = template.expand(source, {})
            self.assertEqual(errors, [] if expected is not None else [('bad-literal', 0)])
            if expected is not None:
                self.assertEqual(result, expected)

    def test_levels_and_variable_names(self):
        for source, level, names in LEVELS:
            parts, errors = template.parse(source)
            self.assertEqual(errors, [])
            self.assertEqual(template.level(parts), level)
            self.assertEqual(template.variable_names(parts), names)

    def test_encoding_table(self):
        v = {'var': "!'()*", 'q': "!'()*", 'p1': 'My%20File.txt', 'p2': '50%', 'p3': '%zz', 'p4': '%2f', 'e': '\u00e9', 'name': '\u4f60\u597d\u4e16\u754c'}
        for source, expected in ENCODING:
            self.assertEqual(template.expand(source, v), (expected, []))

    def test_undefined_values_table(self):
        v = {'n': None, 'el': [], 'ln': [None], 'eo': {}, 'no': {'a': None}, 'es': '', 'x': '1', 'y': '2', 'l': ['a', None, 'b'], 'o': {'a': '1', 'b': None}}
        for source, expected in UNDEFINED:
            self.assertEqual(template.expand(source, v), (expected, []))

    def test_number_tokens_table(self):
        v = json_io.loads_strict(b'{"a":37.760,"b":-0.0,"c":1e3,"d":6,"e":1E-2,"f":1e+5}')
        for source, expected in NUMBERS:
            self.assertEqual(template.expand(source, v), (expected, []))

    def test_prefix_cases(self):
        for source, expected in [('{name:3}', 'abc'), ('resource:///{name:3}', 'resource:///abc'), ('{var:9999}', 'value')]:
            self.assertEqual(template.expand(source, {'name': 'abcdef', 'var': 'value'}), (expected, []))
        self.assertEqual(template.parse('{keys:1}')[1], [])
        self.assertEqual(template.expand('{keys:1}', {'keys': {'a': 'b'}})[1], [('prefix-on-composite', 5)])

    def test_fuzz_no_crash(self):
        rng = random.Random(6570)
        alphabet = "{}+#./;?&=,!@|:*%0129aZ_-'$() " + '\u00e9\u4f60\U0001d11e\x00\n\ud800\ufffe'
        variables = {'a': 'x y', 'b': ['1', None, '%2'], 'x': {'k': 'v'}, 'Z_': '', 'a.b': None, '%20': 'q'}
        allowed = {'bad-literal', 'unclosed-expression', 'empty-expression', 'reserved-operator', 'bad-varname', 'bad-prefix', 'prefix-on-composite'}
        for _ in range(3000):
            source = ''.join(rng.choice(alphabet) for _ in range(rng.randrange(14)))
            parts, parse_errors = template.parse(source)
            result, errors = template.expand(source, variables)
            for kind, offset in errors:
                self.assertIn(kind, allowed)
                self.assertIn(offset, range(len(source)))
            if not errors:
                self.assertTrue(all(0x21 <= ord(c) <= 0x7e for c in result))
                self.assertIn(template.level(parts), range(1, 5))
            if not parse_errors:
                self.assertTrue(all(e[0] == 'prefix-on-composite' for e in errors))
