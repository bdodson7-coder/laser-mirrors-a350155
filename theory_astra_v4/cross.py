"""Supplemental GPU test. Windows, run using the project's CUDA PyTorch venv."""
import os,ctypes,sys,subprocess,json,time
from pathlib import Path
if os.name=='nt':
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),64)
os.environ['CUDA_CACHE_DISABLE']='1'
os.environ['OMP_NUM_THREADS']='1'
def idle():
    s=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True)
    print(s.strip(),flush=True)
    util,mem=map(int,s.split(','))
    if util>12 or mem>1800:raise RuntimeError('GPU in use')
idle()
import numpy as np, torch
from cudart import Cuda
D=[(-1,0),(0,-1),(1,0),(0,1)]
sites=[(0,0),(0,1),(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)]
def check(file):
    _,shape,sym,data=json.loads(Path(file).read_text())
    assert sym and len(shape)==4
    weights={tuple(k):v for k,v in data}
    assert max(map(abs,weights.values()))<10**12
    cells={(i,j):4*i+j for i,row in enumerate(shape) for j,x in enumerate(row) if x=='1'}
    W=np.zeros((64,172),np.int64)
    idx=np.full((64,9),16,np.int32)
    ports=[]
    for (r,c),a in cells.items():
      for d,(dr,dc) in enumerate(D):
        e=a*4+d
        b=idx[e,0]=cells.get((r+dr,c+dc),-1)
        i,j=(c,min(r,r+dr)) if dr else (r,min(c,c+dc))
        if b==-1:
            ports.append(e)
            W[e,0]=weights.get((0,i,j,-1,-1,0,0,-1),0)
            continue
        for t,(u,v) in enumerate(sites):
            idx[e,t+1]=cells.get((j+v,i+u) if dr else (i+u,j+v),16)
        for pq in range(9):
            key=(0,i,j,*divmod(pq,3))
            w=W[e,1+pq*19:1+(pq+1)*19]
            w[0]=weights.get(key+(0,0,-1),0)
            for l,uv in enumerate(sites[2:]):
                for code in range(3):w[1+3*l+code]=weights.get(key+uv+(code,),0)
    assert len(ports)==16
    send=lambda a:torch.from_numpy(a).to('cuda')
    inputs=[send(np.asarray(ports,np.int32)),send(idx),send(W)]
    ma=sum(1<<a for a in cells.values())
    masks=np.asarray([m for m in range(65536) if m&ma==m],np.int32)
    counts=np.array([1<<int(m).bit_count() for m in masks])
    start=time.time()
    cap=0; steps=0; itmax=0; j=0
    while j<len(masks):
        k=j+np.searchsorted(counts[j:].cumsum(),1<<20,side='right')
        sub=counts[j:k]
        n=int(sub.sum())
        lay=send(np.repeat(masks[j:k],sub))
        src=send(np.repeat((sub.cumsum()-sub).astype(np.int32),sub))
        buf=lambda t,n:torch.empty(n,device='cuda',dtype=t)
        val=buf(torch.long,16*n);dest=buf(torch.int,16*n);flag=buf(torch.int,1)
        p=buf(torch.long,n);q=buf(torch.long,n);p.zero_();flag.zero_()
        grid=(n+15)//16
        C.launch(sim,grid,256,[n,lay,src,*inputs,val,dest,flag])
        assert not flag.item()
        for i in range(1024):
            flag.zero_()
            C.launch(relax,grid,256,[n,val,dest,p,q,flag])
            p,q=q,p
            if i%4==3 and not flag.item():break
        else:raise ArithmeticError(('cycle or inconclusive',j,k))
        itmax=max(itmax,i+1)
        cap=max(cap,p.max().item())
        steps+=n*16;j=k
        del val,dest,p,q
        if j%100==0:print(j,steps,cap,flush=True)
    assert steps==16*3**len(cells)
    print(file,steps,'ordinary cap',cap,'rounds',itmax,'seconds',round(time.time()-start,2),flush=True)
C=Cuda()
mod,_=C.compile(Path('cross.cu').read_text(),['--gpu-architecture=sm_86'])
sim=C.func(mod,'simulate'); relax=C.func(mod,'relax')
for f in sys.argv[1:]:check(f)
