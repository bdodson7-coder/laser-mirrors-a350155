from pathlib import Path
import ast,json
old=Path("../../theory_astra_v3/standalone.py").read_text(encoding="utf8")
script=old[old.index("from collections"):]
def change(before, after):
    global script
    assert script.count(before)==1, before
    script=script.replace(before,after)
embed=next(a for a in ast.parse(script).body if isinstance(a,ast.Assign) and isinstance(a.targets[0],ast.Name) and a.targets[0].id=="embedded")
lines=script.splitlines()
oldline=lines[embed.lineno-1]
data=ast.literal_eval(embed.value)
p=json.loads(data["primary.json"])
p[0]="2.31259761"
data["primary.json"]=json.dumps(p)
change(oldline,"embedded = "+repr(data))
change("def prepare(path,aux=False):",
"""# Potential in units of the embedded integer ledger.
# Rows use incoming signs +, -, columns use codes empty, backslash, slash.
H_TOKEN=((-8988302,-114358766,87570603),(8986764,63242305,-769))
TOKEN_SPREAD=max(0,*H_TOKEN[0],*H_TOKEN[1])-min(0,*H_TOKEN[0],*H_TOKEN[1])

def prepare(path,aux=False):""")
change("""    delta=min(tilted[-1,-1,0,0,-1]+tilted[p,q,0,0,-1]+sum(
        min(tilted[p,q,di,dj,z] for z in range(3)) for di,dj in offsets)
        for p,q in product(range(3),repeat=2))
    if not aux: assert delta>0""",
"""    lower={(p,q):tilted[-1,-1,0,0,-1]+tilted[p,q,0,0,-1]+sum(
        min(tilted[p,q,di,dj,z] for z in range(3)) for di,dj in offsets)
        for p,q in product(range(3),repeat=2)}
    margins=[]
    for j in (1,-1):
        for (p,q),cost in lower.items():
            old,dest=(flip[p],q) if j==1 else (q,flip[p])
            i=-j if old==2 else j
            margins.append(b**max(0,-j)*cost + b**(-j)*H_TOKEN[j<0][dest]
                           - H_TOKEN[i<0][old])
    delta=min(lower.values()) if aux else min(margins)
    if not aux: assert delta>1500""")
change("def replay(n,rot,E):","def replay(n,rot,E,aux):")
change("    hist=Counter()\n    while", "    hist=Counter()\n    sources=Counter()\n    while")
change("        x=grid[r][c]\n        if", """        x=grid[r][c]
        token=b**(-r-c)*H_TOKEN[dr+dc<0]['.BS'.index(x)]
        if v==1: initial_token=token
        if""")
change("            hist[y,z,bool(dr),tuple(pat)]+=1", """            hist[y,z,bool(dr),tuple(pat)]+=1
            sources[r+c]+=1""")
change("""    mass=sum(k*b**(-s) for s,k in depths.items())
    assert mass*delta<=total
    return v,mass,ledger""","""    mass=sum(k*b**(-s) for s,k in sources.items())
    correction=token-initial_token
    assert -TOKEN_SPREAD<=correction<=TOKEN_SPREAD
    if not aux: assert mass*delta<=total+correction
    return v,correction,ledger""")
change("replay(n,r,caps) for","replay(n,r,caps,aux) for")
change("    upper=4*M+X+Y","    upper=4*M+X+Y+4*TOKEN_SPREAD")
change("    J=d*(1+B)+B*min(pairs)","    J=2*d+B*min(pairs)")
change("            v,_,ledger=L[n,rot]", "            v,token,ledger=L[n,rot]\n            total+=token")
change("    assert base==Q(231267407,100000000) and ratio==2 and factor<=Q(23421,1000)",
       "    assert base==Q('2.31259761') and ratio==2 and factor<=Q('23.5')")
head='''"""Exact A350155 certificate with a telescoping beam potential.
Run with Python 3.9+ and assertions enabled. The default uses the standard
library. --fast uses g++ (C++17) for the exhaustive local-window checks.
Window verifier and integer tables adapted from theory_astra_v3/standalone.py.
"""
'''
Path('standalone_global.py').write_text(head+script,encoding='utf8')
