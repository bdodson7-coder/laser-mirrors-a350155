#include <windows.h>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <algorithm>
#include <string>
#include <vector>
using namespace std;
constexpr int N=5,S=N+2,M=N*N/2+N/2+1;
int step[4]={S,-S,1,-1},cnt=0,high=0;
int main(){
 SetPriorityClass(GetCurrentProcess(),IDLE_PRIORITY_CLASS);
 SetProcessAffinityMask(GetCurrentProcess(),1);
 int L=1;for(int i=1;i<M;i++)L*=3;
 for(int c=0;c<=2;c++)for(int a=0;a<L;a++){
  unsigned char g[S*S]={},t[M];int v=a;
  for(int i=0;i<M;i++){
    int j=i/N,k=i%N;
    int z=1;if(i!=M-N+c)z=v%3+1,v/=3;
    t[i]=g[(j+1)*S+k+1]=g[(N-j)*S+k+1]=z;
  }
  int p=4*S+1+c,d=0,h=0;
  while(g[p]){if(g[p]>1){d^=g[p];g[p]^=1;h++;}p+=step[d];}
  if(h>=60){
    printf("%d %d %d %d ",2*h,c,p,d);
    for(auto e:t)putchar("?.\\/"[e]);putchar('\n');cnt++;
  }
  high=max(high,h);
 }
 printf("%d %d\n",cnt,2*high);
}
