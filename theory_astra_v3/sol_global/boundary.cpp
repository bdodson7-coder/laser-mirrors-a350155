// Optional fast path of verify.py. All charge arithmetic is signed integer.
// Compiled with assertions enabled. The input keys are checked by Python first.
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
using Z=long long;
constexpr Z B=100000000000000LL;
struct Rule{
    Z boundary, pair[3][3], third[3][3][6][3];
    int sample[6];
};
Rule table[2][17][18]; // second coordinate shifted right by one
int R[16],C[16],id[17][17],H,W,m;
int at(int r,int c){return r>=0&&r<H&&c>=0&&c<W?id[r][c]-1:-1;}
int dr[]={-1,0,1,0},dc[]={0,-1,0,1};
int du[]={-1,-1,1,1,0,0},dv[]={0,1,0,1,-1,2};
struct Step{Rule* rule; int next, samples[6];} stepinfo[16][4];
struct Visit{int s,t; Z g,p,q,u;};
int main(){
    bool sym;
    cin>>H>>W>>sym;assert(H>0&&W>0&&H<=16&&W<=16);
    for(int i=0;i<H;i++){
        string row;cin>>row;
        for(int j=0;j<W;j++)if(row[j]=='1'){
            assert(m<16);R[m]=i;C[m]=j;id[i][j]=++m;
        }
    }
    int nrow;cin>>nrow;
    for(int k=0;k<nrow;k++){
        int o,i,j,p,q,di,dj,z;Z v;
        cin>>o>>i>>j>>p>>q>>di>>dj>>z>>v;
        assert(cin && -B<=v && v<=B);
        Rule &a=table[o][i][j+1];
        if(p<0)a.boundary=v;
        else if(z<0)a.pair[p][q]=v;
        else for(int l=0;l<6;l++)if(di==du[l]&&dj==dv[l]){
            a.third[p][q][l][z]=v;a.sample[l]=1;
        }
    }
    vector<pair<int,int>> ports;
    for(int a=0;a<m;a++)for(int d=0;d<4;d++){
        int r=R[a],c=C[a];
        bool vert=dr[d]!=0;
        int i=vert?c:r,j=(vert?r:c)-(d<2);
        Step &s=stepinfo[a][d];
        s.rule=&table[vert&&!sym][i][j+1];
        s.next=at(r+dr[d],c+dc[d]);
        if(s.next<0)ports.emplace_back(a,d);
        for(int l=0;l<6;l++)if(s.rule->sample[l]){
            int y=i+du[l],x=j+dv[l];
            s.samples[l]=at(vert?x:y,vert?y:x);
            assert(s.samples[l]>=0);
        }
    }
    Z count=0,cap[4][16][16]={};
    for(int mask=0;mask<(1<<m);mask++){
        Z E=0; int top=H-1,left=W-1; int bit[16]={},n=1;
        for(int a=0;a<m;a++)if(mask>>a&1){bit[a]=n;n*=2;top=min(top,R[a]);left=min(left,C[a]);}
        vector<Z> f(n);
        vector<Visit> graph;
        graph.reserve(n*ports.size());
        for(int s=0;s<n;s++)for(auto entry:ports){
            int a=entry.first,d=entry.second,t=s;
            Z sum=stepinfo[a][d].rule->boundary,low=min(sum,0LL),high=max(sum,0LL),sub=high;
            d^=2;
            for(int length=1;;length++){
                assert(length<=4*m*n);
                if(bit[a]){
                    d^=(t&bit[a])?3:1;
                    t^=bit[a];
                }
                const Step &step=stepinfo[a][d];
                const Rule &rule=*step.rule;
                int b=step.next;
                Z x=rule.boundary;
                if(b>=0){
                    auto code=[&](int j){return bit[j]?1+int(bool(t&bit[j])!=(d<2)):0;};
                    int p=code(d<2?b:a),q=code(d<2?a:b);
                    x=rule.pair[p][q];
                    for(int l=0;l<6;l++)if(rule.sample[l])x+=rule.third[p][q][l][code(step.samples[l])];
                }
                // Before addition |sum| <= 1000 B and |x| <= 7 B.
                sum+=x;
                assert(sum>=-1000*B&&sum<=1000*B);
                low=min(low,sum);high=max(high,sum);sub=max(sub,sum-low);
                if(b<0)break;
                a=b;
            }
            graph.push_back({s,t,sum,high,sum-low,sub});
            f[t]=max(f[t],sum-low);
        }
        count+=graph.size();
        auto relax=[&](vector<Z> &potential) {
            for(int it=0;;it++){
                assert(it<n);
                bool changed=false;
                for(auto &v:graph){
                    Z value=potential[v.s]+v.g;
                    if(value>potential[v.t]){
                        assert(value<=10000*B);
                        potential[v.t]=value;changed=true;
                    }
                }
                if(!changed)break;
            }
        };
        vector<Z> whole(n);
        relax(whole);
        relax(f);
        Z bounds[4]={};
        for(auto &v:graph){
            assert(whole[v.t]>=whole[v.s]+v.g);
            assert(f[v.t]>=f[v.s]+v.g&&f[v.t]>=v.q);
            bounds[0]=max(bounds[0],whole[v.t]);
            bounds[1]=max(bounds[1],f[v.t]);
            bounds[2]=max(bounds[2],whole[v.s]+v.p);
            bounds[3]=max({bounds[3],f[v.s]+v.p,v.u});
        }
        for(int k=0;k<4;k++)
            for(int r=0;r<=top;r++)for(int c=0;c<=left;c++)
                cap[k][r][c]=max(cap[k][r][c],bounds[k]);
    } 
    cout<<count;
    for(int k=0;k<4;k++)for(int r=0;r<H;r++)for(int c=0;c<W;c++)cout<<" "<<cap[k][r][c];
    cout<<"\n";
}


