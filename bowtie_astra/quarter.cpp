// Secondary center. Two off-axis corners differ from their vertical partners on each side.
#include <windows.h>
#include <algorithm>
#include <cstdio>
#include <string>
using namespace std;
#ifndef BOARD_N
#define BOARD_N 9
#endif
constexpr int N=BOARD_N,S=N+2,M=N/2;
int step[4]={S,-S,1,-1};
char g[S*S];
long long leaves=0,joins=0;
int best=0,cm,row,ca,cb;
void dfs(int p,int d,int h,int a){
 int flips[4096],nf=0;
 while(g[p] && g[p]!=4){
    int i=p/S,j=p%S;
    if((i==1||i==N)&&(j==1||j==N)){
       if(a<0 && i==N&&j==1&&d==3)a=h+1;
       else if(a<0||j==1)break;
    }
    if(g[p]>1){
       d^=g[p];g[p]^=1;flips[nf++]=p;h++;
    }else if(i==M+1&&d<=1&&a>=0){
       bool sym=true;
       for(int u=1;u<=M && sym;u++)for(int v=1;v<=N;v++)
          if(g[u*S+v]!=g[(N+1-u)*S+v]){sym=false;break;}
       if(sym){
          joins++;
          if(2*(a+h)>best){
             best=2*(a+h);
             printf("%d %d %d %d %d %d %d ",best,j-1,a,row,ca,cb,cm);
             for(int u=1;u<=M+1;u++)for(int v=1;v<=N;v++){
                int z=g[u*S+v];
                if(d==1&&z>=2&&z<=3)z^=1;
                putchar("?.\\/."[z]);
             }
             puts("");fflush(stdout);
          }
          break;
       }
    }
    p+=step[d];
 }
 if(g[p]==4){
    int q=(N+1-p/S)*S+p%S;
    for(int t=1;t<=3;t++){
       g[p]=g[q]=t;dfs(p,d,h,a);
    }
    g[p]=g[q]=4;
 }else leaves++;
 while(nf)g[flips[--nf]]^=1;
}
int main(){
 SetPriorityClass(GetCurrentProcess(),IDLE_PRIORITY_CLASS);
 SetProcessAffinityMask(GetCurrentProcess(),1);
 const string base[]={R"(/./\/.\)",R"(//\\\//)",R"(.\//\\.)",R"(\/.\.\\)"};
 for(row=1;row<M;row++)for(ca=1;ca<N-1;ca++)for(cb=ca+1;cb<N-1;cb++){
   for(int i=0;i<N;i++){
     int a=min(i,N-1-i);
     for(int j=0;j<N;j++){
       int b=j-(j>ca)-(j>cb);
       int z=4;
       if(N==7 || (a!=row&&j!=ca&&j!=cb)){
          char ch=N==7?base[a][j]:base[a-(a>row)][b];
          z=(ch=='.'?1:ch=='\\'?2:3);
          if(i==N-1&&(j==0||j==N-1))z^=1;
       }
       g[(i+1)*S+j+1]=z;
     }
   }
   for(cm=0;cm<N;cm++){
      int p=(M+1)*S+cm+1;
      int old=g[p];if(old!=1&&old!=4)continue;
      g[p]=1;
      dfs(p+S,0,0,-1);
      g[p]=old;
   }
   if(N==7)return 0;
 }
 fprintf(stderr,"leaves=%lld joins=%lld best=%d\n",leaves,joins,best);
}
