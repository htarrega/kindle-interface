# 3_design.py IN OUT
#  - covers: no three-dot button (long press still opens the menu) and no "downloaded" check mark
#  - header: the Read / Unread filters are always visible as buttons; the active one is filled
from hbcedit import *

# Covers: showThreeDotMenu is always false
f = only(f for f in code if named(f) == 'LibraryBadgeableImage')
i = at(f, 'GetById', 'showThreeDotMenu')
I = code[f]
assert [x.instruction for x in I[i + 1:i + 4]] == ['LoadConstTrue', 'JStrictEqual', 'Mov']
r = val(I[i + 1], 0)
assert val(I[i + 3], 0) == r
off = [ins('LoadConstFalse', reg(r))]
rewrite_function(h, f, {i + 1: off, i + 3: off})
print('covers: no three-dot button, fid', f)

# Covers: drop the "downloaded" badge in the last filter of the badge conversion
parent = only(f for f in code if named(f) == 'transformV1BadgesToV2KPPAssetCoverBadge' and 'isMappable' in strings(f))
j = at(parent, 'GetByIdShort', 'filter')
assert code[parent][j + 1].instruction == 'CreateClosure'
f = val(code[parent][j + 1], 2)
assert [x.instruction for x in code[f][-2:]] == ['Not', 'Ret'] and headers[f]['frameSize'] >= 2
grow_function(h, f, 0, [
    ins('LoadParam', reg(0), num('UInt8', 1)),
    get(0, 0, 'content'),
    get(0, 0, 'badge'),
    text(1, 'downloaded'),
    ins('JStrictNotEqual', ('Addr8', False, ('after', 0)), reg(0), reg(1)),
    ins('LoadConstFalse', reg(0)),
    ins('Ret', reg(0)),
])
print('covers: no downloaded mark, fid', f)

# Header: the filter bar lists selected options; also list the ones whose id ends in "read" (read, unread)
base, _, f = header()
I = code[f]
assert [x.instruction for x in I[:3]] == ['LoadParam', 'GetByIdShort', 'JmpFalse'] and strings(f) == ['selected', 'push']
assert (val(I[0], 0), val(I[1], 0), val(I[2], 1)) == (2, 0, 0) and headers[f]['frameSize'] == 11
assert not any(x.instruction == 'Call' for x in I)      # growing the frame is only safe without variadic calls
grow_function(h, f, 2, [
    ins('JmpTrue', ('Addr8', False, ('after', 0)), reg(0)),
    get(3, 2, 'filter_id'),
    get(4, 3, 'slice'),
    ins('LoadConstInt', reg(0), num('Imm32', -4 & 0xFFFFFFFF)),
    ins('Call2', reg(3), reg(4), reg(3), reg(0)),
    text(4, 'read'),
    ins('StrictEq', reg(0), reg(3), reg(4)),
], extra_regs=2)
print('header: read/unread always listed, fid', f)

# Header: show each option's real state and no "remove" cross
f = method(base, '_renderHeaderFilterOption')
I = code[f]
a, b = at(f, 'PutNewOwnById', 'showRemovableIcon'), at(f, 'PutNewOwnById', 'optionSelected')
option = next(val(x, 0) for x in I if x.instruction == 'LoadParam' and val(x, 1) == 1)
assert I[a - 1].instruction == 'LoadConstTrue' and I[b - 1].instruction == 'LoadConstFalse'
rewrite_function(h, f, {a - 1: [ins('LoadConstFalse', reg(val(I[a - 1], 0)))],
                        b - 1: [get(val(I[b - 1], 0), option, 'selected')]})
print('header: real state, fid', f)

# Header: the list no longer changes when a filter is toggled, so always accept the new state
def inner(f):
    for g in closures(f):
        yield g
        yield from inner(g)


f = only(f for f in inner(base) if {'_getSelectedFilterOptions', '_equalSelectedOptions', 'filterOptionsBeforeWrap'} <= set(strings(f)))
i = only(i for i, x in enumerate(code[f]) if x.instruction == 'JmpTrue')
rewrite_function(h, f, {i: [ins('LoadConstUndefined', reg(val(code[f][i], 1)))]})
print('header: refresh on every change, fid', f)

hbc.dump(h, open(dst, 'wb'))
