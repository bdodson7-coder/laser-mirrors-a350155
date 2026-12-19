// Exhaustive Hamming ball about a witness. Free search of the first divergence.
#include <windows.h>
#include <cstdio>
#include <algorithm>
using namespace std;
constexpr int N=9,S=N+2;
int step[4]={S,-S,1,-1};
long long leaves=0;
int best=0,c;
char g[S*S],mid[S*S],base[S*S];
void dfs(int p,int d,int h,int rem){
 int flips[4096],nf=0;
 while(g[p]!=0 && g[p]!=4){
   if(g[p]>=2){d^=g[p];g[p]^=1;flips[nf++]=p;h++;}
   p+=step[d];
 }
 if(g[p]==4){
    for(int t=1;t<=3;t++){
       if(!rem&&t!=base[p])continue;
       g[p]=mid[p]=t;
       dfs(p,d,h,rem-(t!=base[p]));
    }
    g[p]=4;mid[p]=base[p];
 }else{
    leaves++;
    if(h>best){
       best=h;
       printf("%d %d ",best,c);
       for(int i=1;i<=N;i++)for(int j=1;j<=N;j++)putchar("?.\\/."[mid[i*S+j]]);
       puts("");fflush(stdout);
    }
 }
 while(nf)g[flips[--nf]]^=1;
}
int main(int argc,char** argv){
 SetPriorityClass(GetCurrentProcess(),IDLE_PRIORITY_CLASS);
 SetProcessAffinityMask(GetCurrentProcess(),1);
 char a[100];
 for(int k=2;k<argc;k++){
    FILE *f=fopen(argv[k],"r");fgets(a,100,f);
    best=0;leaves=0;
    for(int i=1;i<=N;i++){
       fgets(a,100,f);
       for(int j=1;j<=N;j++){
         int t=a[j-1]=='.'?1:a[j-1]=='\\'?2:3;
         g[i*S+j]=4;mid[i*S+j]=base[i*S+j]=t;
       }
    }
    fclose(f);
    for(c=0;c<N;c++)dfs(S+c+1,0,0,atoi(argv[1]));
    fprintf(stderr,"%s radius=%s leaves=%lld best=%d\n",argv[k],argv[1],leaves,best);fflush(stderr);
 }
}
