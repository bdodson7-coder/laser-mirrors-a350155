// Free border around an unmodified inner board. Search all top entries, one orientation per input.
#include <windows.h>
#include <cstdio>
#include <algorithm>
using namespace std;
constexpr int N=9,S=N+2;
int step[4]={S,-S,1,-1};
long long leaves=0;
int best=0,c;
char g[S*S],mid[S*S];
void dfs(int p,int d,int h){
 int flips[4096],nf=0;
 while(g[p]!=0 && g[p]!=4){
   if(g[p]>=2){d^=g[p];g[p]^=1;flips[nf++]=p;h++;}
   p+=step[d];
 }
 if(g[p]==4){
    for(int t=1;t<=3;t++){
       g[p]=mid[p]=t;
       dfs(p,d,h);
    }
    g[p]=mid[p]=4;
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
 for(int k=1;k<argc;k++){
    FILE *f=fopen(argv[k],"r");fgets(a,100,f);
    best=0;leaves=0;
    for(int i=1;i<=N;i++){
       if(i>1&&i<N)fgets(a,100,f);
       for(int j=1;j<=N;j++){
         int t=i==1||i==N||j==1||j==N?4:a[j-2]=='.'?1:a[j-2]=='\\'?2:3;
         g[i*S+j]=mid[i*S+j]=t;
       }
    }
    fclose(f);
    for(int k=0;k<4;k++){
       for(c=0;c<N;c++)dfs(S+c+1,0,0);
       char tmp[S*S];
       for(int i=1;i<=N;i++)for(int j=1;j<=N;j++){
         int z=mid[i*S+j];
         tmp[j*S+N+1-i]=(z==2||z==3)?z^1:z;
       }
       for(int i=1;i<=N;i++)for(int j=1;j<=N;j++)g[i*S+j]=mid[i*S+j]=tmp[i*S+j];
    }
    fprintf(stderr,"%s leaves=%lld best=%d\n",argv[k],leaves,best);fflush(stderr);
 }
}
