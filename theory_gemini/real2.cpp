#include <bits/stdc++.h>
using namespace std;
int n;int hits(const vector<char>&a){static thread_local vector<char> g;g=a;int r=-1,c=0,y=1,x=0,h=0;for(;;){r+=y;c+=x;if(r<0||c<0||r>=n||c>=n)return h;char&m=g[r*n+c];if(m==1){swap(y,x);m=2;h++;}else if(m==2){int t=y;y=-x;x=-t;m=1;h++;}}}
int main(int c,char**v){n=atoi(v[1]);int diag=atoi(v[2]);double T=atof(v[3]);mt19937 R(7*n+diag);vector<int> ok;
 for(int i=0;i<n;i++)for(int j=0;j<n;j++){int d=min(abs(i-j),abs(i+j-n+1));if(d<=2&&(d||diag))ok.push_back(i*n+j);}
 int best=0;vector<char> B;auto t0=clock();auto el=[&]{return double(clock()-t0)/CLOCKS_PER_SEC;};
 while(el()<T){vector<char>a(n*n);for(int p:ok)a[p]=R()%3;double cur=log(1+hits(a));double len=60000;
  for(int s=0;s<len&&el()<T;s++){auto b=a;int k=1+R()%3;while(k--)b[ok[R()%ok.size()]]=R()%3;int h=hits(b);double w=log(1+h),tmp=.35*(1-s/len)+.01;
   if(w>=cur||exp((w-cur)/tmp)>R()/4294967296.){a=b;cur=w;}if(h>best)best=h,B=b;}}
 printf("n=%d diag %s best %d ",n,diag?"allowed":"empty",best);for(int i=0;i<n;i++){for(int j=0;j<n;j++)putchar(".BS"[B[i*n+j]]);putchar(i<n-1?'/':'\n');}}
