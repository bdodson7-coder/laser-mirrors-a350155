/* Independent CUDA cross-check of all ordinary visits of a full 4x4
   or V3 14-cell window. States of a fixed mirror layout are contiguous.
   The potential measures the best continuation, computed backwards. */
typedef long long Z;
extern "C" __global__ void simulate(int states,const int *layout,const int *first,
   const int *entries,const int *lookup,const Z *w,Z *value,int *dest,int *failure){
  int e=blockIdx.x*blockDim.x+threadIdx.x,s=e>>4;
  if(s>=states)return;
  int mask=layout[s],base=first[s],state=s-base;
  int port=entries[e&15],a=port>>2,d=(port&3)^2;
  Z g=w[port*172];
  for(int step=0;step<20000;step++){
    int bit=1<<__popc(mask&((1<<a)-1));
    if((mask>>a)&1){
       d^=(state&bit)?3:1;
       state^=bit;
    }
    int edge=4*a+d;
    const int* R=lookup+edge*9;
    int next=R[0];
    const Z* T=w+edge*172;
    if(next<0){
      value[e]=g+T[0];dest[e]=base+state;return;
    }
    int directed=d<2?~state:state;
    int pair=0;
    #pragma unroll
    for(int i=0;i<8;i++){
      int pos=R[i+1]; // 16 is the sentinel empty cell
      int k=(mask>>pos)&1?1+((directed>>__popc(mask&((1<<pos)-1)))&1):0;
      if(i<2)pair=pair*3+k;
      else g+=T[2+pair*19+3*(i-2)+k];
    }
    g+=T[1+pair*19];
    a=next;
  }
  *failure=1;
}
extern "C" __global__ void relax(int n,const Z *val,const int *dest,
    const Z *p,Z *q,int *changed){
  int e=blockIdx.x*blockDim.x+threadIdx.x,s=e>>4;
  Z z=s<n?val[e]+p[dest[e]]:0;
  #pragma unroll
  for(int k=8;k;k>>=1){
    Z v=__shfl_down_sync(0xffffffff,z,k,16);
    z=z>v?z:v;
  }
  if(s<n && (e&15)==0){
    q[s]=p[s]>z?p[s]:z;
    if(z>p[s])atomicExch(changed,1);
  }
}
