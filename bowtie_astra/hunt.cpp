// Midpoint search with exact lazy optimization of random subsets of the variables.
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#include <cstring>
#include <vector>
using namespace std;
constexpr int N=9,S=N+2,M=N/2,K=(M+1)*N;
int step[4]={S,-S,1,-1},first[K],partner[S*S];
unsigned seed=20261218;
int rng(int n){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return (seed*(unsigned long long)n)>>32;}
struct Mid{
 char b[K];int c,h;
 bool operator<(const Mid &other)const{return h>other.h;}
};
int best=0;
long long leaves=0;
char g[S*S],mid[S*S];
Mid pick;
int ties;
void dfs(int p,int d,int h){
 int flips[1024],nf=0;
 while(g[p]&&g[p]!=4){
   if(g[p]>=2){d^=g[p];g[p]^=1;flips[nf++]=p;h++;}
   p+=step[d];
 }
 if(g[p]==4){
    int q=partner[p];
    for(int t=1;t<=3;t++){
       g[p]=g[q]=mid[p]=mid[q]=t;
       dfs(p,d,h);
    }
    g[p]=g[q]=mid[p]=mid[q]=4;
 }else{
    leaves++;
    if(h>pick.h || (h==pick.h && !rng(++ties))){
       if(h>pick.h)ties=1;
       pick.h=h;
       for(int i=0;i<K;i++)pick.b[i]=mid[first[i]];
       if(h>best){
         best=h;
         printf("%d %d %lld %d 0 0 %d ",2*h,pick.c,leaves,seed,d);
         for(int i=0;i<K;i++)putchar("?.\\/."[pick.b[i]]);
         puts("");fflush(stdout);
         if(best>884)exit(0);
       }
    }
 }
 while(nf)g[flips[--nf]]^=1;
}
void solve(Mid &s){
 pick.c=s.c;pick.h=-1;s.b[K-N+s.c]=1;
 for(int i=0;i<K;i++){
    int x=first[i],y=partner[x];
    mid[x]=g[x]=g[y]=mid[y]=s.b[i];
 }
 dfs((M+2)*S+s.c+1,0,0);
 s=pick;
 for(char &t:s.b)if(t==4)t=rng(3)+1;
}
int main(int argc,char **argv){
 SetPriorityClass(GetCurrentProcess(),IDLE_PRIORITY_CLASS);
 SetProcessAffinityMask(GetCurrentProcess(),1);
 for(int i=0;i<K;i++){
    int x=first[i]=(i/N+1)*S+i%N+1,y=(N-i/N)*S+i%N+1;
    partner[x]=y;partner[y]=x;
 }
 vector<Mid> pool;
 int h,c,d;char b[100];
 while(scanf("%d%d%*s%*s%*s%*s%d%s",&h,&c,&d,b)==4){
   Mid s;s.c=c;
   for(int i=0;i<K;i++)s.b[i]=b[i]=='.'?1:b[i]=='\\'?2:3;
   solve(s);if(2*s.h!=h)abort();if(h>500)pool.push_back(s);
 }
 long long budget=atoll(argv[1]);
 for(int gen=0;leaves<budget;gen++){
   Mid s;
   if(pool.empty()||rng(5)==0){
     s.c=rng(N);for(auto &x:s.b)x=rng(3)+1;
   }else{
     s=pool[rng(pool.size())];
     for(int j=rng(11)+2;j;j--)s.b[rng(K)]=rng(3)+1;
     if(!rng(7))s.c=rng(N);
   }
   solve(s);Mid top=s;
   double T=0.26;
   for(int t=0;t<1300;t++){
      Mid tmp=s;
      int k=1+rng(3);if(!rng(15))k=6+rng(6);
      for(int j=0;j<k;j++){
          int a=rng(K);tmp.b[a]=k>3?4:1+(tmp.b[a]+rng(2))%3;
      }
      if(!rng(45))tmp.c=rng(N);
      solve(tmp);T*=0.9977;
      if(tmp.h>=s.h||rng(1000000)<1000000*exp((tmp.h-s.h)/((s.h+2)*T)))s=tmp;
      if(tmp.h>top.h)top=tmp;
   }
   int count=0;
   for(auto &x:pool)if(x.h==top.h)count++;
   if(count<3){pool.push_back(top);sort(pool.begin(),pool.end());if(pool.size()>120)pool.pop_back();}
 }
 fprintf(stderr,"leaves=%lld best=%d\n",leaves,best*2);
}
