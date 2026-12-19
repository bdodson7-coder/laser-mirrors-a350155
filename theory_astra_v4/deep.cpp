// Floating-point separation oracle. No part of the verification.
#include <bits/stdc++.h>
using namespace std;
using Key=array<int,8>; // orientation, i,j, p,q, di,dj,z (-1 if none)
map<Key,int> lookup;
vector<Key> keys;
struct Edge{int to,end;};
struct Graph{
 int mask, n;
 vector<Edge> edges;
 vector<unsigned short> features;
};
vector<Graph> graphs;
int h,w,m,nport,mode;
int idx[32][32],cell[32][2]; thread_local int pow2[32];
int dr[]={-1,0,1,0}, dc[]={0,-1,0,1};
int loc(int r,int c){return r>=0&&c>=0&&r<h&&c<w?idx[r][c]:-1;}
struct Port{int a,d;};
vector<Port> ports;
struct Feature{
 int i,j,ori;
 int p,q;
 int ext;
 int pairs[3][3];
 int sites[6], triple[6][3][3][3];
} ff[32][4];
int id(Key k){
 auto [it,b]=lookup.emplace(k,keys.size());
 if(b)keys.push_back(k);
 return it->second;
}
int du[]={-1,-1,1,1,0,0},dv[]={0,1,0,1,-1,2};
extern "C" __declspec(dllexport) int setup(int H,int W,int mask,int sym,int M,int* dest){
 h=H;w=W;mode=M;
 memset(idx,-1,sizeof(idx));
 for(int i=0;i<h;i++)for(int j=0;j<w;j++)if(mask>>(i*w+j)&1){
  idx[i][j]=m;cell[m][0]=i;cell[m++][1]=j;
 }
 for(int a=0;a<m;a++)for(int d=0;d<4;d++){
  int r=cell[a][0],c=cell[a][1],b=loc(r+dr[d],c+dc[d]);
  Feature &f=ff[a][d];
  int v=!(d&1),i=v?c:r,j=(v?r:c)-(d<2),o=sym?0:v;
  if(b<0){
   ports.push_back({a,d});
   f.ext=id({o,i,j,-1,-1,0,0,-1});
   continue;
  }
  f.p=d<2?b:a; f.q=d<2?a:b;
  for(int p=0;p<3;p++)for(int q=0;q<3;q++){
   f.pairs[p][q]=id({o,i,j,p,q,0,0,-1});
   for(int u=0;u<6;u++){
    int x=i+du[u],y=j+dv[u],z=loc(v?y:x,v?x:y);
    f.sites[u]=z;
    if(z>=0&&mode>=2&&((p&&q)||mode==3))
     for(int t=0;t<3;t++)f.triple[u][p][q][t]=id({o,i,j,p,q,du[u],dv[u],t});
   }
  }
 }
 nport=ports.size();
 memcpy(dest,keys.data(),keys.size()*sizeof(Key));
 return keys.size();
}
void makegraph(Graph &g,int mask){
 int k=0;
 for(int a=0;a<m;a++)pow2[a]=(mask>>a&1)?(1<<k++):0;
 g.mask=mask;g.n=1<<k;
 g.edges.reserve(g.n*nport);g.features.reserve(g.n*nport*9);
 for(int s=0;s<g.n;s++)for(auto [a,d]:ports){
  auto &fs=g.features;
  int t=s;
  fs.push_back(ff[a][d].ext);d^=2;
  while(true){
   if(pow2[a]){d^=t&pow2[a]?3:1;t^=pow2[a];}
   int b=loc(cell[a][0]+dr[d],cell[a][1]+dc[d]);
   auto &f=ff[a][d];
   if(b<0){fs.push_back(f.ext);break;}
   int u=d>=2?t:~t;
   auto code=[&](int l){return pow2[l]?1+bool(pow2[l]&u):0;};
   int p=code(f.p),q=code(f.q);
   fs.push_back(f.pairs[p][q]);
   if(mode>=2&&((p&&q)||mode==3))for(int j=0;j<6;j++)if(f.sites[j]>=0)
     fs.push_back(f.triple[j][p][q][code(f.sites[j])]);
   a=b;
  }
  g.edges.push_back({t,(int)fs.size()});
 }
}
extern "C" __declspec(dllexport) void add(int mask){
 graphs.emplace_back();
 graphs.back().mask=mask;
}
thread_local vector<double> costs,A;
thread_local vector<int> policy,seen;
int separate(Graph &g,double* wts,int cap,int *out,double eps){
 int n=g.n;
 A.assign(n,0);policy.assign(n,-1);costs.resize(n*nport);
 int start=0;
 for(int e=0;e<n*nport;e++){
  double c=0;
  for(;start<g.edges[e].end;start++)c+=wts[g.features[start]];
  costs[e]=c;
 }
 int tot=0;
 for(int it=1;it<=min(n+2,500);it++){
  bool ch=false;
  for(int i=0;i<n;i++){
   double best=A[i];int be=-1;
   for(int e=i*nport;e<(i+1)*nport;e++){
    double c=costs[e]+A[g.edges[e].to];
    if(c>best+eps){be=e;best=c;}
   }
   if(be>=0){ch=true;policy[i]=be;A[i]=best;}
  }
  if(!ch)return 0;
  if(it==min(n+2,500)||it==5||it==10||it==20||it==40||it==80||it==160||it==320){
   seen.assign(n,-1);
   for(int i=0;i<n;i++)if(seen[i]<0){
    int j=i;
    while(seen[j]<0&&policy[j]>=0){seen[j]=i;j=g.edges[policy[j]].to;}
    if(seen[j]!=i)continue;
    int v=j;double z=0;
    do{int e=policy[v];z+=costs[e];v=g.edges[e].to;}while(v!=j);
    if(z<eps*2)continue;
    int* row=out+tot*keys.size();fill(row,row+keys.size(),0);
    do{int e=policy[v];for(int l=e?g.edges[e-1].end:0;l<g.edges[e].end;l++)row[g.features[l]]++;v=g.edges[e].to;}while(v!=j);
    if(++tot>=cap)return tot;
   }
   if(tot)return tot;
  }
 }
 return 0;
}
extern "C" __declspec(dllexport) int cuts(double *wts,int cap,int *out,int start,int count,double eps){

 static atomic<long long> space{0};
 const int th=4;
 static int offset[th]={};
 int wins[th]={},high[th]={};
 int quota=cap/th;
 auto worker=[&](int k){
   int tot=0;
   int size=(count+th-1-k)/th;
   int active=min(60,size);
   int first=(size>active)?offset[k]%(size-active):0;
   for(int u=0;u<size;u++){
     int pos=u<active?u:active+(u-active+first)%(size-active);
     int i=k+th*pos;
     auto &saved=graphs[i];
     Graph temp;
     if(saved.edges.empty()){
       makegraph(temp,saved.mask);
       if(space.load()<(4700LL<<20)){
          space+=temp.edges.capacity()*8+temp.features.capacity()*2;
          swap(temp,saved);
       }
     }
     auto &g=saved.edges.empty()?temp:saved;
     int prev=tot;
     tot+=separate(g,wts,min(14,quota-tot),out+(k*quota+tot)*keys.size(),eps);
     if(tot>prev){
       high[k]=max(high[k],u);
       if(pos>=active)swap(saved,graphs[k+th*((i*2137+tot*3)%active)]);
     }
     if(tot>=quota || (u>=active && tot>0)){
        if(u>=active)offset[k]=pos+1-active;
        break;
     }
   }
   wins[k]=tot;
 };
 vector<thread> jobs;
 for(int k=1;k<th;k++)jobs.emplace_back(worker,k);
 worker(0);
 for(auto &j:jobs)j.join();
 int tot=0;
 for(int k=0;k<th;k++){
   memmove(out+tot*keys.size(),out+k*quota*keys.size(),wins[k]*keys.size()*sizeof(int));
   tot+=wins[k];
 }
 return tot;
}
extern "C" __declspec(dllexport) int maskat(int i){return graphs[i].mask;}
