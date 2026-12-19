// Enumerate insertions in a row-reflection time-symmetric midpoint. Branch on first visit.
#include <windows.h>
#include <cstdio>
#include <algorithm>
#include <string>
using namespace std;
constexpr int N=9,S=N+2,M=N/2;
int step[4]={S,-S,1,-1};
long long nodes=0,leaves=0;
int highest=0,cm,row,ca,cb,mode;
char g[S*S],mid[S*S];
void dfs(int p,int d,int h){
 int flips[4096],nf=0;
 while(g[p]!=0 && g[p]!=4){
   if(g[p]>=2){d^=g[p];g[p]^=1;flips[nf++]=p;h++;}
   p+=step[d];
 }
 if(g[p]==4){
    nodes++;
    int q=(N+1-p/S)*S+p%S;
    for(int t=1;t<=3;t++){
       g[p]=g[q]=mid[p]=mid[q]=t;
       dfs(p,d,h);
    }
    g[p]=g[q]=mid[p]=mid[q]=4;
 }else{
    leaves++;
    if(h>highest){
       highest=h;
       printf("%d %d %d %d %d %d %d ",2*h,cm,row,ca,cb,mode,d);
       for(int i=1;i<=M+1;i++)for(int j=1;j<=N;j++)putchar("?.\\/."[mid[i*S+j]]);
       puts("");fflush(stdout);
    }
 }
 while(nf)g[flips[--nf]]^=1;
}
int main(){
 SetPriorityClass(GetCurrentProcess(),IDLE_PRIORITY_CLASS);
 SetProcessAffinityMask(GetCurrentProcess(),1);
 const string base[]={"/.\\//.\\","\\\\\\////",".\\////.","//.\\.\\/"};
 for(mode=0;mode<2;mode++)
 for(row=0;row<M;row++)for(ca=0;ca<N;ca++)for(cb=ca+1;cb<N;cb++){
   for(int i=0;i<N;i++){
     int a=min(i,N-1-i);
     for(int j=0;j<N;j++){
       int b=j-(j>ca)-(j>cb);
       int z=4;
       if(a!=row && j!=ca && j!=cb){
          char ch=base[a-(a>row)][b];
          z=(ch=='.'?1:ch=='\\'?2:3);
          if(mode && z>=2)z^=1;
       }
       mid[(i+1)*S+j+1]=g[(i+1)*S+j+1]=z;
     }
   }
   for(cm=0;cm<N;cm++){
      int p=(M+1)*S+cm+1;
      int old=g[p];if(old!=1&&old!=4)continue;
      mid[p]=g[p]=1;
      dfs(p+S,0,0);
      mid[p]=g[p]=old;
   }
   if(ca==N-2){fprintf(stderr,"mode=%d row=%d leaves=%lld nodes=%lld\n",mode,row,leaves,nodes);fflush(stderr);}
 }
}
