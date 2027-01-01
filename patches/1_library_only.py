# 1_library_only.py ORIGINAL OUT
# Derived from patch_library2.py (kindle-kt4-patches, Iceman253, MIT), which uses KPP_Patch (Sighery and notmarek, MIT).
#  - no "collection not synced" popup and no store button
#  A) navigateToHome() opens the Library
#  F) app start on KPP_HOME becomes KPP_LIBRARY
#  G, H) no bottom bar, and its space goes to the Library
# KPP_Patch's patch_store_button is not used: it blanks strings that share storage with others in 5.19.2.
import sys, logging
logging.basicConfig(level=logging.WARNING)
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kpp_patch.patcher import KindleHBC, patches
from kpp_patch.patcher.common import _bare_to_typed
from hbctool.hbc.hbcbase import InstructionDisassembled, InstructionArgumentDisassembled as Arg
from hbcgrow import grow_function, rewrite_function

orig, out = sys.argv[1], sys.argv[2]
k = KindleHBC(orig)
for p in (patches.patch_collection_not_synced_popup,):
    p(k)
k.patch_func('storeButton', patches.EMPTY_OBJECT)
h = k.hbcs
S = k.find_string
hdr = lambda fid: h.getObj()['functionHeaders'][fid]


def uses_string(fn, sid, op=None):
    return any(a.is_string and a.arg_value == sid and (op is None or ins.instruction == op)
               for ins in fn.instructions for a in ins.arguments)


# A) navigateToHome -> navigateToLibrary (the real one, which references KPPViews.KPP_HOME)
cands = [fid for fid, fn in k.find_all_funcs_by_name('navigateToHome') if uses_string(fn, S('KPP_HOME'))]
assert len(cands) == 1, cands
fid = cands[0]
sid = S('navigateToLibrary')
assert k.patch_func_by_id(fid, _bare_to_typed([
    ("LoadThisNS", [("Reg8", False, 1)]),
    ("GetById", [("Reg8", False, 2), ("Reg8", False, 1), ("UInt8", False, 1), ("UInt16", True, sid)]),
    ("Call1", [("Reg8", False, 0), ("Reg8", False, 2), ("Reg8", False, 1)]),
    ("Ret", [("Reg8", False, 0)]),
]))
print(f"A) navigateToHome (fid {fid}) -> navigateToLibrary")

# F) app-start redirect. Find the function that reads `appStartedParams` and copies
#    appStartedParams.activeAppID into viewSettings (GetById appStartedParams; JmpFalseLong; ... activeAppID).
asp, aid, vp = S('appStartedParams'), S('activeAppID'), S('viewParams')
found = []
for fid in range(h.getFunctionCount()):
    try:
        fn = h.getDisassembledFunction(fid)
    except Exception:
        continue
    I = fn.instructions
    for i in range(len(I) - 1):
        if (I[i].instruction == 'GetById' and I[i].arguments[3].arg_value == asp
                and I[i + 1].instruction == 'JmpFalseLong'
                and I[i].arguments[0].arg_value == I[i + 1].arguments[1].arg_value):
            found.append((fid, i))
assert len(found) == 1, found
fid, i = found[0]
fn = h.getDisassembledFunction(fid)
r_asp = fn.instructions[i].arguments[0].arg_value        # register holding appStartedParams (truthy here)
# Scratch registers: must be existing ones that are dead here (growing frameSize shifts Hermes' outgoing-call
# argument registers at the top of the frame and breaks every variadic call in the function).
# Pick the first two registers (other than r_asp) that the straight-line code after the insertion point writes
# before reading.
def dead_after(I, start):
    written, read, dead = set(), set(), []
    for ins in I[start:]:
        if ins.instruction.startswith('J') or ins.instruction in ('Ret', 'Throw'):
            break
        regs = [a.arg_value for a in ins.arguments if a.arg_type == 'Reg8']
        if not regs:
            continue
        srcs = regs[1:] if not ins.instruction.startswith('Put') else regs
        read |= {r for r in srcs if r not in written}
        if not ins.instruction.startswith('Put'):
            d = regs[0]
            if d not in read and d not in written and d != r_asp:
                dead.append(d)
            written.add(d)
    return dead
dead = dead_after(fn.instructions, i + 2)
assert len(dead) >= 2, dead
assert len(dead) >= 4, dead
rA, rB, rC, rD = dead[0], dead[1], dead[2], dead[3]
# how this function reaches the component (`this` of the enclosing class): the instructions right before
# `GetByIdShort rX, rComp, c, "navigation"`
I0 = fn.instructions
nav_sid = S('navigation')
j = next(j for j, x in enumerate(I0) if x.instruction == 'GetByIdShort' and x.arguments[3].arg_value == nav_sid)
assert I0[j - 2].instruction == 'GetEnvironment' and I0[j - 1].instruction == 'LoadFromEnvironment', (I0[j - 2], I0[j - 1])
env_level = I0[j - 2].arguments[1].arg_value
env_slot = I0[j - 1].arguments[2].arg_value
nav_cache = I0[j].arguments[2].arg_value
rc_sav = hdr(fid)['highestReadCacheIndex'] + 1
hdr(fid)['highestReadCacheIndex'] = rc_sav
cache_aid = next(ins.arguments[2].arg_value for ins in fn.instructions
                 if ins.instruction == 'GetByIdShort' and ins.arguments[3].arg_value == aid)
# Each PutById site needs its OWN write-cache slot: Hermes property caches are keyed by hidden class only, so
# two sites sharing a slot on the same object write into each other's property slot.
wc1 = hdr(fid)['highestWriteCacheIndex'] + 1
wc2 = wc1 + 1
assert wc2 < 256
hdr(fid)['highestWriteCacheIndex'] = wc2


def ins(op, *args):
    return InstructionDisassembled(instruction=op, arguments=[Arg(t, s, v) for t, s, v in args])


new = [
    ins('GetByIdShort', ('Reg8', False, rA), ('Reg8', False, r_asp), ('UInt8', False, cache_aid), ('UInt8', True, aid)),
    ins('LoadConstString', ('Reg8', False, rB), ('UInt16', True, S('KPP_HOME'))),
    ins('JStrictNotEqual', ('Addr8', False, ('after', 0)), ('Reg8', False, rA), ('Reg8', False, rB)),
    ins('LoadConstString', ('Reg8', False, rA), ('UInt16', True, S('KPP_LIBRARY'))),
    ins('PutById', ('Reg8', False, r_asp), ('Reg8', False, rA), ('UInt8', False, wc1), ('UInt16', True, aid)),
    ins('NewObject', ('Reg8', False, rB)),
    ins('PutNewOwnByIdShort', ('Reg8', False, rB), ('Reg8', False, rA), ('UInt8', True, S('view'))),
    ins('PutById', ('Reg8', False, r_asp), ('Reg8', False, rB), ('UInt8', False, wc2), ('UInt16', True, vp)),
    # tell the native side the Library is the active view (it then sends the Library's chrome config,
    # e.g. the "Search Kindle" hint): component.navigation.setActiveKPPView({view: "KPP_LIBRARY"})
    ins('GetEnvironment', ('Reg8', False, rC), ('UInt8', False, env_level)),
    ins('LoadFromEnvironment', ('Reg8', False, rC), ('Reg8', False, rC), ('UInt8', False, env_slot)),
    ins('GetByIdShort', ('Reg8', False, rC), ('Reg8', False, rC), ('UInt8', False, nav_cache), ('UInt8', True, nav_sid)),
    ins('GetById', ('Reg8', False, rD), ('Reg8', False, rC), ('UInt8', False, rc_sav), ('UInt16', True, S('setActiveKPPView'))),
    ins('Call2', ('Reg8', False, rD), ('Reg8', False, rD), ('Reg8', False, rC), ('Reg8', False, rB)),
]
assert aid < 256 and S('view') < 256
size0 = hdr(fid)['bytecodeSizeInBytes']
grow_function(h, fid, i + 2, new, extra_regs=0)
print(f"   scratch registers r{rA}, r{rB}, r{rC}, r{rD} (dead after insertion point)")
print(f"F) app-start handler (fid {fid}): KPP_HOME -> KPP_LIBRARY redirect inserted after inst {i + 1}; "
      f"{size0} -> {hdr(fid)['bytecodeSizeInBytes']} bytes, relocated to {hdr(fid)['offset']}")

# G) hide the bottom bar
found = list(k.find_all_funcs_by_name('ChromeFooter'))
assert len(found) == 1
fid = found[0][0]
assert k.patch_func_by_id(fid, _bare_to_typed([("LoadConstNull", [("Reg8", False, 0)]),
                                                ("Ret", [("Reg8", False, 0)])]))
print(f"G) ChromeFooter (fid {fid}) -> return null")

# H) main app window component: treat props.hideBottomChrome as always true, so the fixed-height bottom View
#    (footer + "book in bottom bar") isn't rendered and the app content uses the full height.
#    Each `GetById r0, props, "hideBottomChrome"` (6 bytes) -> 3x LoadConstTrue r0 (2 bytes each).
hbc_sid = S('hideBottomChrome')
hits = []
for fid in range(h.getFunctionCount()):
    try:
        fn = h.getDisassembledFunction(fid)
    except Exception:
        continue
    idx = [i for i, x in enumerate(fn.instructions) if x.instruction == 'GetById' and x.arguments[3].arg_value == hbc_sid]
    if len(idx) == 2:
        hits.append((fid, fn, idx))
assert len(hits) == 1, [x[0] for x in hits]
fid, fn, idx = hits[0]
I = list(fn.instructions)
for i in reversed(idx):
    dst = I[i].arguments[0].arg_value
    I[i:i + 1] = _bare_to_typed([("LoadConstTrue", [("Reg8", False, dst)])] * 3)
size0 = hdr(fid)['bytecodeSizeInBytes']
k.replace_func(fid, fn, I)
assert hdr(fid)['bytecodeSizeInBytes'] == size0 and k.check_func_patch(fid, I)
print(f"H) main window (fid {fid}): hideBottomChrome forced true at insts {idx}")

k.dump(out)
print("wrote", out)
