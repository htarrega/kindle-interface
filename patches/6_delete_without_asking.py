# 3_delete_without_asking.py IN OUT
# The delete dialogs for on-device documents are treated as confirmed: in the state machine,
# the initial state jumps straight to `return next(action)`.
import sys,logging
logging.disable(logging.INFO)
sys.path.insert(0,__file__.rsplit('/',1)[0])
from hbctool import hbc
from hbcgrow import _size
src,dst=sys.argv[1:3]; h=hbc.load(open(src,'rb')); hd=h.getObj()['functionHeaders']
s=lambda i:h.getString(i)[0]
raw=bytearray(open(src,'rb').read()); done=[]
for f in range(h.getFunctionCount()):
    n=s(hd[f]['functionName'])
    if n not in('DeleteLocalDocumentConfirmation$','DeleteDocumentConfirmation$'): continue
    I=h.getDisassembledFunction(f).instructions; off=[];x=0
    for i in I: off.append(x); x+=_size(i)
    txt={s(a.arg_value) for i in I for a in i.arguments if a.is_string}
    if 'library.dialog.body.delete_sideloaded' not in txt: continue
    zero=[i.arguments[0].arg_value for i in I if i.instruction=='LoadConstZero']; assert len(zero)==1,zero
    abrupt=[k for k,i in enumerate(I) if i.instruction.startswith('GetById') and any(a.is_string and s(a.arg_value)=='abrupt' for a in i.arguments)]
    jumps=[k for k,i in enumerate(I) if 'StrictEqual' in i.instruction and i.instruction.startswith('J') and zero[0] in [a.arg_value for a in i.arguments[1:]]]
    print(f,n,[(hex(off[k]),I[k].instruction,[a.arg_value for a in I[k].arguments]) for k in jumps],'abrupt',[hex(off[k]) for k in abrupt])
    done.append((f,off[jumps[0]],I[jumps[0]].instruction,off[abrupt[0]]))
assert len(done)==2
import hashlib
for f,o,ins,t in done:
    p=hd[f]['offset']+o; d=t-o
    if ins=='JStrictEqualLong': raw[p+1:p+5]=d.to_bytes(4,'little',signed=True)
    elif ins=='JStrictEqual': assert -128<=d<=127; raw[p+1:p+2]=d.to_bytes(1,'little',signed=True)
    else: raise SystemExit('unexpected jump '+ins)
# The added code sits after the original footer, so a new footer is appended.
L=int.from_bytes(raw[32:36],'little'); assert L==len(raw),(L,len(raw))
raw[32:36]=(len(raw)+20).to_bytes(4,'little'); raw+=hashlib.sha1(bytes(raw)).digest(); open(dst,'wb').write(raw); print('ok',dst)
