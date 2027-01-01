# 4_all_button.py IN OUT (runs after 3_design.py)
# An "All" button before Read / Unread in the library header: clears every filter, filled when none is active.
# It is one more option in the header's own list: {filter_id: 'all', filter_val: 0}; 0 is what "Clear all" sends.
from hbcedit import *

base, listed, per_option = header()

# While listing the options, remember on the list itself whether any is selected
I = code[per_option]
i = at(per_option, 'GetByIdShort', 'push')
assert I[i - 1].instruction == 'LoadFromEnvironment' and val(I[i - 1], 0) == val(I[i], 1) == 1 and val(I[0], 0) == 2
grow_function(h, per_option, i, [
    get(0, 2, 'selected'),
    ins('JmpFalse', ('Addr8', False, ('after', 0)), reg(0)),
    ins('PutById', reg(1), reg(0), num('UInt8', 0), ('UInt16', True, ids['selected'])),
])

# Then put "All" first, unless this view has no filters
I = code[listed]
assert [x.instruction for x in I[-2:]] == ['LoadFromEnvironment', 'Ret'] and val(I[-1], 0) == 0
grow_function(h, listed, len(I) - 1, [
    get(1, 0, 'length'),
    ins('JmpFalse', ('Addr8', False, ('after', 0)), reg(1)),
    ins('NewObject', reg(2)),
    text(1, 'all'), put(2, 'filter_id', 1),
    ins('LoadConstZero', reg(1)), put(2, 'filter_val', 1),
    ins('LoadConstTrue', reg(1)), put(2, 'enabled', 1),
    get(1, 0, 'selected'), ins('Not', reg(1), reg(1)), put(2, 'selected', 1),
    get(1, 0, 'unshift'),
    ins('Call2', reg(1), reg(1), reg(0), reg(2)),
])
print('all button: option, fids', per_option, listed)

# The header draws nothing until it knows the width of every listed option. It measures them in an invisible
# row built from Amazon's own options, so "All" has to be added to that row too.
f = method(base, '_renderInvisibleFilterBarOptions')
I = code[f]
i = at(f, 'GetById', '_renderShowMoreOption')
assert [x.instruction for x in I[i:i + 4]] == ['GetById', 'LoadConstUInt8', 'Call3', 'Call2']
this, row, no, empty = val(I[i], 1), val(I[i + 3], 2), val(I[i + 2], 4), 10
assert (this, row, no) == (9, 4, 6) and any(
    x.instruction == 'LoadConstString' and val(x, 0) == empty and h.getString(val(x, 1))[0] == '' for x in I)
grow_function(h, f, i + 4, [
    ins('NewObject', reg(11)),
    text(3, 'all'), put(11, 'filter_id', 3),
    get(3, this, '_renderHeaderFilterOption'),
    ins('Call4', reg(3), reg(3), reg(this), reg(11), reg(no), reg(empty)),
    get(5, row, 'push'),
    ins('Call2', reg(3), reg(5), reg(row), reg(3)),
])
print('all button: measured, fid', f)

# Its name: a text the app already has in every language
f = only(f for f in code if named(f) == 'formatFilterOptionName')
I = code[f]
i18n = next(k for k, x in enumerate(I) if x.instruction == 'GetByIdShort' and h.getString(val(x, 3))[0] == 'default')
assert [x.instruction for x in I[i18n - 2:i18n]] == ['GetEnvironment', 'LoadFromEnvironment']
assert I[0].instruction == 'LoadParam' and val(I[0], 0) == 1 and I[1].instruction == 'LoadConstUndefined' and val(I[1], 0) == 4
grow_function(h, f, 2, [
    get(0, 1, 'filter_id'),
    text(2, 'all'),
    ins('JStrictNotEqual', ('Addr8', False, ('after', 0)), reg(0), reg(2)),
    ins('GetEnvironment', reg(0), num('UInt8', val(I[i18n - 2], 1))),
    ins('LoadFromEnvironment', reg(0), reg(0), num('UInt8', val(I[i18n - 1], 2))),
    get(3, 0, 'default'),
    text(0, 'profiles.general_labels.all'),
    ins('Call2', reg(0), reg(3), reg(4), reg(0)),
    ins('Ret', reg(0)),
])
print('all button: name, fid', f)

hbc.dump(h, open(dst, 'wb'))
