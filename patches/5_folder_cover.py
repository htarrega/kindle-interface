# 5_folder_cover.py IN OUT COLLECTION_UUID IMAGE_PATH (optional)
# The native side gives collections no cover path in the grid, so they are drawn as grey boxes.
# Give one collection an image that is already on the Kindle.
import sys
sys.argv, (uuid, image) = sys.argv[:3], sys.argv[3:5]
from hbcedit import *


def spell(d, t, word):
    """Leave `word` in register d (t is scratch), joining strings already in the bundle: the table cannot grow."""
    best = [[]] + [None] * len(word)
    for e in range(1, len(word) + 1):
        for b in range(e):
            p = word[b:e]
            if p in ids and ids[p] < 65536:
                load = text(t, p)
            elif b and p.isdigit() and len(p) < 10 and str(int(p)) == p:
                load = ins('LoadConstInt', reg(t), num('Imm32', int(p)))
            else:
                continue
            if best[b] is not None and (best[e] is None or len(best[b]) + 2 < len(best[e])):
                best[e] = best[b] + [load, ins('Add', reg(d), reg(d), reg(t))]
    assert best[-1], 'cannot spell ' + word
    return [text(d, '')] + best[-1]


f = only(f for f in code if strings(f) == ['default', 'format_cover_image_source', 'cover_image_path'])
I = code[f]
i = at(f, 'GetById', 'cover_image_path')
assert val(I[i], 0) == 0 and headers[f]['frameSize'] == 11 and not any(x.instruction == 'Call' for x in I)
grow_function(h, f, i + 1, [
    ins('GetEnvironment', reg(5), num('UInt8', 0)),
    ins('LoadFromEnvironment', reg(5), reg(5), num('UInt8', 0)),
    get(5, 5, 'uuid')] + spell(6, 7, uuid) + [
    ins('JStrictNotEqualLong', ('Addr32', False, ('after', 0)), reg(5), reg(6))] + spell(0, 7, image), extra_regs=5)
print('folder cover, fid', f)

hbc.dump(h, open(dst, 'wb'))
