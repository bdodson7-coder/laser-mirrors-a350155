// One corner of the band |i-j|<=2, K diagonal layers, any empty cells.
// usage: band2 K wa wb F maxsweeps tips [empty cells as row,col ...]
// wa,wb = weights of crossings at offset 0 and 1. tips=1 lets the beam use the
// outer ends of the band, as on a real board. Keeps 2^(number of mirrors) states.
#include <bits/stdc++.h>
using namespace std; typedef uint32_t u; typedef long long ll;
int main(int c,char**v){
 int K=atoi(v[1]);ll wa=atoi(v[2]),wb=atoi(v[3]),F=atoll(v[4]);int maxit=atoi(v[5]),tips=atoi(v[6]);
 set<pair<int,int>> em;for(int i=7;i<c;i++){int y,x;if(sscanf(v[i],"%d,%d",&y,&x)!=2)return 2;em.insert({y,x});}
 map<pair<int,int>,int> id;vector<pair<int,int>> cell;vector<u> bit;int n=0;
 for(int m=0;m<K;m++)for(int a=0;a<3;a++)for(int s=0;s<(a?2:1);s++){
  pair<int,int>p=s?make_pair(m+a,m):make_pair(m,m+a);id[p]=cell.size();cell.push_back(p);bit.push_back(em.count(p)?0:1u<<n++);}
 int Y[]={1,0,-1,0},X[]={0,1,0,-1}; // travel: 0 down 1 right 2 up 3 left
 // side: -1 forbidden, 0 free tip, 1/2 outer offset 0/1, 3/4 inner offset 0/1
 auto side=[&](int y,int x,int d){int q=y+Y[d],p=x+X[d];
  if(q<0||p<0){int o=q<0?x:y;return o<2?1+o:-1;}
  if(q>=K&&p>=K){int o=d==0?p-K:q-K;return 3+o;}
  return d<2&&tips?0:-1;};
 vector<array<int,4>> nx(cell.size());struct P{int i,d,s;};vector<P> in;
 for(int i=0;i<(int)cell.size();i++)for(int d=0;d<4;d++){auto p=cell[i];auto it=id.find({p.first+Y[d],p.second+X[d]});
  if(it!=id.end())nx[i][d]=it->second;else{int s=side(p.first,p.second,d);nx[i][d]=-2-s;if(s>=0)in.push_back({i,(d+2)%4,s});}}
 ll g[5]={0,-F*wa,-F*wb,wa,wb};u N=1u<<n;vector<u> b(N+1),e;
 for(u s=0;s<N;s++){b[s]=e.size();for(auto&P:in){u t=s;int i=P.i,d=P.d;
  while(i>=0){if(bit[i]){d=t&bit[i]?3-d:d^1;t^=bit[i];}i=nx[i][d];} // bit 0 = backslash, 1 = slash
  int q=-2-i;if(q>=0)e.push_back(t|u(P.s*5+q)<<n);}}
 b[N]=e.size();printf("mirrors %d transitions %zu\n",n,e.size());
 // good update order: transitions that touch no outer side
 vector<ll> h(N);vector<unsigned char> deg(N);vector<u> o;vector<bool> z(N);
 auto ok=[&](u x){int a=x/5,q=x%5;return(a==0||a>2)&&(q==0||q>2);};
 for(u x:e)if(ok(x>>n))deg[x&(N-1)]++;
 for(u s=0;s<N;s++)if(!deg[s])o.push_back(s);
 for(size_t i=0;i<o.size();i++)for(u j=b[o[i]];j<b[o[i]+1];j++)if(ok(e[j]>>n)&&!--deg[e[j]&(N-1)])o.push_back(e[j]&(N-1));
 for(u x:o)z[x]=1;
 for(u s=0;s<N;s++)if(!z[s])o.push_back(s);
 reverse(o.begin(),o.end());
 vector<int> f(N,-1);
 for(int it=1;it<=maxit;it++){u ch=0;ll mx=0;
  for(u s:o){for(u j=b[s];j<b[s+1];j++){u x=e[j]>>n;ll w=h[e[j]&(N-1)]+g[x/5]+g[x%5];if(w>h[s]){h[s]=w;f[s]=j;ch++;}}mx=max(mx,h[s]);}
  if(!ch){printf("PASS max potential %lld\n",mx);return 0;}
  if(it%5==0||it<5){vector<int> seen(N,-1);
   for(u s=0;s<N;s++)if(seen[s]<0){u j=s;while(seen[j]<0&&f[j]>=0)seen[j]=s,j=e[f[j]]&(N-1);
    if(f[j]<0||seen[j]!=(int)s)continue;
    ll A[5]={},t=0;u i=j;do{u x=e[f[i]]>>n;A[x/5]++;A[x%5]++;t+=g[x/5]+g[x%5];i=e[f[i]]&(N-1);}while(i!=j);
    if(t>0){printf("FAIL closed history: outer (%lld,%lld) inner (%lld,%lld)\n",A[1],A[2],A[3],A[4]);return 0;}}}
 }
 puts("UNDECIDED");}
