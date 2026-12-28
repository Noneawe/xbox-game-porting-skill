#!/usr/bin/env python3
"""fpbal.py <src/recomp/gen> [sub_XXXXXXXX...]: x87 stack balance of every generated function, a fixpoint over the call graph.
ROOT lines name the smallest functions whose pushes and pops do not balance; look there for ffree, emms, fxch or a cut function."""
import re,glob,collections,sys
F={}
for f in sorted(glob.glob(sys.argv[1]+'/recomp_0*.c')):
    cur=None
    for l in open(f):
        m=re.match(r'^void (sub_[0-9A-F]+)\(void\)\s*$',l)
        if m: cur=m[1]; F[cur]=[]; continue
        if l.startswith('}'): cur=None
        if cur: F[cur].append(l)
P={}
for n,L in F.items():
    ev=[]
    for l in L:
        l=re.sub(r'/\*.*?\*/','',l)
        m=re.match(r'^(loc_[0-9A-F]+)\s*:',l)
        if m: ev.append(('L',m[1]))
        d=len(re.findall(r'\bfp_push\(',l))-len(re.findall(r'\bfp_pop\(\)',l))
        if d: ev.append(('d',d))
        c=re.findall(r'RECOMP_ABI_CALL\([^,]*, (sub_[0-9A-F]+)\)',l)+re.findall(r'^\s*(sub_[0-9A-F]+)\(\);',l)
        for x in c: ev.append(('c',x))
        if 'RECOMP_ICALL' in l or 'RECOMP_ITAIL' in l: ev.append(('i',0))
        g=re.findall(r'goto (loc_[0-9A-F]+)',l); cond=bool(re.search(r'\bif\b|\bcase\b|\bdefault\b',l))
        for x in g: ev.append(('g' if cond else 'G',x))
        if re.search(r'\breturn\b',l): ev.append(('r' if cond else 'R',0))
    P[n]=ev
net={n:0 for n in P}
def run(n):
    ev=P[n]; lab={x[1]:i for i,x in enumerate(ev) if x[0]=='L'}
    seen={}; st=[(0,0)]; out=collections.Counter(); bad=0
    while st:
        i,d=st.pop()
        while i<len(ev):
            k,x=ev[i]
            if k=='L':
                if i in seen:
                    if seen[i]!=d: bad+=1
                    break
                seen[i]=d
            elif k=='d': d+=x
            elif k=='c': d+=net.get(x,0)
            elif k in'gG':
                if x in lab: st.append((lab[x],d))
                if k=='G': break
            elif k in 'rR':
                out[d]+=1
                if k=='R': break
            i+=1
        else: out[d]+=1
    return out,bad
for it in range(12):
    ch=0
    for n in P:
        o,b=run(n)
        v=o.most_common(1)[0][0] if o else 0
        if v!=net[n]: net[n]=v; ch+=1
    print('iter',it,'changed',ch)
    if not ch: break
if len(sys.argv)>2:
    for n in sys.argv[2:]: print(n,run(n),net[n])
c=collections.Counter(net.values()); print(c)
badf=[(n,dict(run(n)[0]),run(n)[1]) for n in P if run(n)[1] or len(run(n)[0])>1]
print(len(badf)); 
for x in badf[:40]: print(x)
print([ (n,v) for n,v in net.items() if v>1 or v<-1][:60])
# smallest self-made imbalance: every callee balanced (0/1/-1), itself large
for n in P:
    if abs(net[n])>1 and all(abs(net.get(e[1],0))<=1 for e in P[n] if e[0]=='c'): print('ROOT',n,net[n],len(P[n]),'icalls',sum(e[0]=='i' for e in P[n]))
print('=== positive')
for n in P:
    if net[n]>1: print(n,net[n],dict(run(n)[0]),'bad',run(n)[1],[(e[1],net.get(e[1])) for e in P[n] if e[0]=='c' and net.get(e[1],0)>0][:4])
print('=== loops that grow')
def grow(n):
    ev=P[n]; lab={x[1]:i for i,x in enumerate(ev) if x[0]=='L'}; seen={}; st=[(0,0)]; g=[]
    while st:
        i,d=st.pop()
        while i<len(ev):
            k,x=ev[i]
            if k=='L':
                if i in seen:
                    if seen[i]!=d: g.append((x,seen[i],d))
                    break
                seen[i]=d
            elif k=='d': d+=x
            elif k=='c': d+=net.get(x,0)
            elif k in'gG':
                if x in lab: st.append((lab[x],d))
                if k=='G': break
            elif k=='R': break
            i+=1
    return g
for n in P:
    if any(e[0]=='i' for e in P[n]): continue
    g=grow(n)
    if g and all(abs(net.get(e[1],0))<=1 for e in P[n] if e[0]=='c'): print(n,g[:3],net[n])
