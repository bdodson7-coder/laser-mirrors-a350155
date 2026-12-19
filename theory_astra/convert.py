"""Round numerical candidates. Always check the result with verify.py."""
from pathlib import Path
import json, math, sys
def convert(file,out,scale=10000):
    a=file.split('_')[-1][:-5]
    low=[0]*3;high=[0]*3;rows=[]
    for name,weights in json.loads(Path(file).read_text()):
        if name[0]=='ext':
            for p,w in weights:
                (low,high)[p][name[1]]=0 if abs(w)<1e-7 else math.floor(w*scale)
        else:
            key=name[1:] if name[0]=='pair' else [name[3],name[4],name[1],name[2],name[5]]
            row=[0]*6
            for (i,j),w in weights:row[2*i+j]=0 if abs(w)<1e-7 else math.floor(w*scale)
            if any(row):rows.append([key,row])
    obj=dict(base=a,low=low,high=high)
    Path(out).write_text(json.dumps(obj)[:-1]+',\n "internal": [\n  '+',\n  '.join(map(json.dumps,sorted(rows)))+'\n ]}\n')
if __name__=='__main__':
    convert(sys.argv[1],sys.argv[2])
