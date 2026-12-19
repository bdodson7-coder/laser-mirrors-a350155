// Optional fast path of verify.py. All charge arithmetic is signed integer.
// Compiled with assertions enabled. The input keys are checked by Python first.
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#ifdef NDEBUG
#error Assertions are required
#endif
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
struct Visit{
    int s,t;
    Z g,x,y;
    bool in,out;
};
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

        for(int l=0;l<6;l++)if(s.rule->sample[l]){
            int y=i+du[l],x=j+dv[l];
            s.samples[l]=at(vert?x:y,vert?y:x);
            assert(s.samples[l]>=0);
        }
    }
    Z count=0,cap[4][16][16]={};

    // Intersect the shape with each possible clipping rectangle.
    for(int top=0;top<H;top++)for(int left=0;left<W;left++)
    for(int bottom=top;bottom<H;bottom++)for(int right=left;right<W;right++){
        int active=0;
        for(int a=0;a<m;a++)if(top<=R[a]&&R[a]<=bottom&&left<=C[a]&&C[a]<=right)
            active|=1<<a;
        if(!active)continue;
        auto has=[&](int a){return a>=0 && (active>>a&1);};
        auto ordinary=[&](int a,int d){
            int r=R[a]+dr[d],c=C[a]+dc[d];
            // Only an edge to a nominal hole or outside the nominal box
            // can also be a crossing between two board cells.
            return r<0||r>=H||c<0||c>=W||
                   (top<=r&&r<=bottom&&left<=c&&c<=right);
        };
        ports.clear();
        for(int a=0;a<m;a++)if(has(a))for(int d=0;d<4;d++)
            if(!has(stepinfo[a][d].next))ports.emplace_back(a,d);
        for(int mask=active;;mask=(mask-1)&active){
            Z E=0; int bit[16]={},n=1;
            for(int a=0;a<m;a++)if(mask>>a&1){bit[a]=n;n*=2;}
            vector<Z> f(n);
            vector<Visit> graph;
            graph.reserve(n*ports.size());
            for(int s=0;s<n;s++)for(auto entry:ports){
                int a=entry.first,d=entry.second,t=s;
                bool in=ordinary(a,d);
                Z x=stepinfo[a][d].rule->boundary,g=0;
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
                    if(!has(b)){
                        bool out=ordinary(a,d);
                        Z y=rule.boundary;
                        if(out)f[t]=max(f[t],g+y);
                        E=max(E,g);
                        graph.push_back({s,t,g,x,y,in,out});
                        break;
                    }
                    auto code=[&](int j){return bit[j]?1+int(bool(t&bit[j])!=(d<2)):0;};
                    int p=code(d<2?b:a),q=code(d<2?a:b);
                    g+=rule.pair[p][q];
                    for(int l=0;l<6;l++)if(rule.sample[l])
                        g+=rule.third[p][q][l][code(step.samples[l])];
                    assert(g>=-1000*B&&g<=1000*B);
                    a=b;
                }
            }
            assert(graph.size()==n*ports.size());
            count+=graph.size();
            auto relax=[&](vector<Z>& f){
            for(int it=0;;it++){
                assert(it<n);
                bool changed=false;
                for(auto &v:graph)if(v.in && v.out){
                    Z value=f[v.s]+v.x+v.g+v.y;
                    if(value>f[v.t]){
                        assert(value<=10000*B);
                        f[v.t]=value;changed=true;
                    }
                }
                if(!changed)break;
            }
            };
            vector<Z> whole(n);
            relax(whole);
            relax(f);
            Z complete=*max_element(whole.begin(),whole.end());
            Z start=*max_element(f.begin(),f.end());
            Z finish=complete;
            E=max(E,start);
            for(auto &v:graph){
                if(v.in && v.out)assert(whole[v.t]>=whole[v.s]+v.x+v.g+v.y);
                if(v.in)finish=max(finish,whole[v.s]+v.x+v.g);
                if(v.out)assert(f[v.t]>=v.g+v.y);
                if(v.in && v.out)assert(f[v.t]>=f[v.s]+v.x+v.g+v.y);
                if(v.in)E=max(E,f[v.s]+v.x+v.g);
                assert(E>=v.g);
            }
            Z bounds[4]={complete,start,finish,E};
            for(int k=0;k<4;k++) cap[k][top][left]=max(cap[k][top][left],bounds[k]);
            if(!mask)break;
        }
    }
    cout<<count;
    for(int k=0;k<4;k++)for(int r=0;r<H;r++)for(int c=0;c<W;c++)cout<<" "<<cap[k][r][c];
    cout<<"\n";
}

