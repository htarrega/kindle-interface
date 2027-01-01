# Shared by the patches that run as "N_name.py IN OUT": loads IN as `h` and offers small editing helpers.
import sys, logging
logging.disable(logging.INFO)
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from hbctool import hbc
from hbctool.hbc.hbcbase import InstructionDisassembled, InstructionArgumentDisassembled as Arg
from hbcgrow import grow_function, rewrite_function

src, dst = sys.argv[1:3]
h = hbc.load(open(src, 'rb'))
headers = h.getObj()['functionHeaders']
ids = {}
for i in range(h.getStringCount()):
    ids.setdefault(h.getString(i)[0], i)
code = {}
for f in range(h.getFunctionCount()):
    try:
        code[f] = h.getDisassembledFunction(f).instructions
    except Exception:
        pass


def ins(op, *args):
    return InstructionDisassembled(instruction=op, arguments=[Arg(*a) for a in args])


def reg(n): return ('Reg8', False, n)
def num(t, n): return (t, False, n)


def get(d, o, name):
    # cache index 0 = no property caching
    i = ids[name]
    return ins('GetByIdShort' if i < 256 else 'GetById', reg(d), reg(o), num('UInt8', 0),
               ('UInt8' if i < 256 else 'UInt16', True, i))


def put(o, name, r):
    i = ids[name]
    return ins('PutNewOwnByIdShort' if i < 256 else 'PutNewOwnById', reg(o), reg(r),
               ('UInt8' if i < 256 else 'UInt16', True, i))


def text(d, name): return ins('LoadConstString', reg(d), ('UInt16', True, ids[name]))
def val(x, n): return x.arguments[n].arg_value


def strings(f):
    return [h.getString(a.arg_value)[0] for x in code[f] for a in x.arguments if a.is_string]


def named(f): return h.getString(headers[f]['functionName'])[0]


def only(found):
    found = list(found)
    assert len(found) == 1, found
    return found[0]


def closures(f): return [val(x, 2) for x in code[f] if x.instruction == 'CreateClosure']


def at(f, op, name):
    return only(i for i, x in enumerate(code[f]) if x.instruction == op
                and any(a.is_string and h.getString(a.arg_value)[0] == name for a in x.arguments))


def method(f, name):
    """The function that constructor f stores as this.name."""
    x = code[f][at(f, 'PutById', name) - 1]
    assert x.instruction == 'CreateClosure'
    return val(x, 2)


def header():
    """The library header's constructor, and its functions that list the options: all, per group, per option."""
    base = only(f for f in code if named(f) == 'BaseLibraryHeader' and '_getSelectedFilterOptions' in strings(f))
    listed = method(base, '_getSelectedFilterOptions')
    per_group = only(closures(listed))
    return base, listed, only(closures(per_group))
