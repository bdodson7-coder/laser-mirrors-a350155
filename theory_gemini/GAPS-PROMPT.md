# Laser and flipping mirrors: the gaps problem

You are a research mathematician with a code tool. Everything you need is in this file. Write plain text math, no LaTeX.

## The puzzle

An n by n grid. Each cell is empty (.), a backslash mirror (B) or a slash mirror (S). A laser enters the top-left cell from above, moving down. When it hits a mirror it turns using the mirror's current tilt, and then that mirror flips. Empty cells do nothing. The laser always escapes. a(n) is the largest possible number of mirror hits (OEIS A350155).

```python
def hits(rows):
    n=len(rows); g=[list(r) for r in rows]
    r,c,dr,dc=-1,0,1,0; h=0
    while True:
        r+=dr; c+=dc
        if not(0<=r<n and 0<=c<n): return h
        if g[r][c]=='B': dr,dc=dc,dr; g[r][c]='S'; h+=1
        elif g[r][c]=='S': dr,dc=-dc,-dr; g[r][c]='B'; h+=1
```

Test your copy first. Brute force must give a(2)=6 and a(3)=18. This board must give 472:
["B.BSB.B","SSBBBBB",".SSBBB.","SB.S.BS",".SSBSS.","BBBSSSS","B.BSS.S"]

## The big question

Find the growth rate r = limsup of a(n)^(1/n). Known: 2 <= r <= 2.3126. Either r = 2, or some family of boards grows faster than 2^n. A small improvement to 2.3126 is not useful.

## Your job: settle the band of width two, with gaps

Look at boards whose mirrors all lie within two cells of one of the two diagonals. Some of those cells may be empty. Do one of these:

- A. Prove that such boards have growth rate at most 2.
- B. Build a real family of such boards that grows faster than 2^n.

Both answers matter. Work on both, because each failed attempt at one is a clue for the other.

## What is already known

Status words: PROVED (by an AI, no human has checked it), CHECKED (by computer), WEAK (evidence only).

1. PROVED, lower bound 2. Start from ["BBB","S.B","BBS"] or ["BBBB","S..B",".BB.","BBSS"]. Wrap a board of size n-2 in a one-cell border whose only mirrors are in columns 0, 1, n-2, n-1: B B B B in the top row, B B S S in the bottom row. Scores for n = 3 to 10: 16, 38, 96, 190, 428, 810, 1768, 3302. Each step of 2 multiplies the score by about 4.

2. PROVED, one mirror. Let x be the crossings of its up and left sides, counted in both directions. Then visits <= 2x+1, and crossings of its right and down sides <= 3x+2. Alone this gives only r <= 3.

3. PROVED, band of width one. If every mirror is within one cell of a diagonal, the rate is at most 2, gaps allowed. Method: treat each corner of the board separately, cut its diagonal layers into groups of at most four, and find a potential h on the mirror states so that for every possible visit: h(after) - h(before) + (weighted crossings toward the center) - F * (weighted crossings on the outer side) <= 0. Adding this over all visits gives crossings out <= F * crossings in + constant. With F = 4^k for k layers, the rate is at most 2.

4. PROVED, one full row of C mirrors. With UL = crossings of all the up sides plus the far left side, and RD = crossings of all the down sides plus the far right side: RD <= (4C-1)*UL + C(C+1). Computer-checked for C = 1 to 8, where both numbers are exact. This factor grows with C, so it does not give 4 per layer by itself.

5. CHECKED by two separate programs, full band of width two. Group five layers. Give a crossing at offset 0 from the corner weight 8, and at offset 1 weight 5. The factor is exactly 4^5 = 1024, with potential at most 14634, over all 300,590,784 transitions. For full groups of 1 to 4 layers, no positive weights work.

6. CHECKED, the obstacle. Empty the diagonal cells (i,i) and keep the other four mirrors of each layer. Then groups of every tested length fail for ALL positive weights. These are closed histories: the mirrors return to their starting state, so they can repeat forever.

| Layers | Outer crossings (offset 0, 1) | Inner crossings (offset 0, 1) | 4^layers |
|---|---|---|---|
| 1 | 0, 1 | 1, 4 | 4 |
| 2 | 0, 1 | 6, 18 | 16 |
| 3 | 0, 1 | 26, 76 | 64 |
| 4 | 0, 1 | 108, 316 | 256 |
| 5 | 0, 1 | 448, 1312 | 1024 |
| 6 | 0, 1 | 1860, 5448 | 4096 |

The growth settles near 4.15 per layer, which would mean a rate near 2.04. So longer groups do not fix it.

7. CHECKED, where the trouble comes from. The table above lets the beam leave and return freely through the side ends of the band, that is, the right side of (i,i+2) and the bottom side of (i+2,i). If those side ends are closed, everything passes at factor 4^k with weights (1,1): the diagonal-empty band with potential at most 4, and the full band with potential at most 10, for 1 to 5 layers. So THE SIDE ENDS ARE THE WHOLE DIFFICULTY.

8. PROVED, what the side ends really are. Between two corners the row is empty. So a beam that leaves the top-left corner through the right side of (i,i+2) travels straight and enters the top-right corner at its mirror image position, and the reverse. Columns join top and bottom corners the same way. Crossings of that wire are therefore equal at both ends, in the same order, with no change in between. The table in item 6 ignores this.

9. PROVED, a simple repair that cannot work. Suppose you charge a price t for each crossing of a side end in one corner and -t in the neighboring corner, so that the prices cancel. The four corners obey the same local rules after reflection. The inequalities are linear, so averaging the two solutions gives a solution with price 0, and item 6 says there is none. Prices that depend on direction fail too, by also averaging with the time-reversed histories (running a path backwards with every mirror flipped is legal). So a proof must use the ORDER of the calls on the side wires, or the joint mirror states of two or more corners, and not just the counts.

10. WEAK. Hill climbing on real boards with empty diagonals gave low scores (142 at n=7, 415 at n=10). The search was weak, so this does not rule out a faster family.

11. PROVED, do not try these. Any method that only compares ordered visit lists cell by cell and edge by edge still allows rate 3. That stays true if you forbid all loops of length o(n), or ask for consistency on every tree-shaped region.

## Suggested route

1. Reproduce items 5 to 7 with the checker below for 1 to 4 layers. That takes seconds.
2. Take the bad histories in item 6 and write out the order in which they use each side wire, with directions.
3. Model two neighboring corners joined by those wires, then all four corners in a ring, with one single beam. Start with one or two layers, where there are few states. Ask whether the joint system can still beat a factor of 4 per layer.
4. If it cannot, find the potential for the joint system and turn it into a proof for any number of layers. Then allow any pattern of empty cells, not only empty diagonals.
5. If it can, turn the joint history into a real board and simulate it at five or more growing sizes. The score must grow by clearly more than 4 for every 2 added to n.

## Checker

C++17. Compile with: g++ -O3 -std=c++17 band2.cpp -o band2
Five layers of the full band needs about 1.5 GB of memory and 2 minutes. Use 1 to 4 layers while exploring. If you have no C++ compiler, rewrite it in Python and stay at 1 to 3 layers.

Expected results:

```
./band2 2 8 5 16 200 1 0,0 1,1                FAIL  outer (0,1) inner (6,18)
./band2 4 8 5 256 200 1 0,0 1,1 2,2 3,3       FAIL  outer (0,1) inner (108,316)
./band2 4 1 1 256 200 0 0,0 1,1 2,2 3,3       PASS  max potential 4
./band2 4 1 1 256 200 0                       PASS  max potential 10
./band2 5 8 5 1024 40 1                       PASS  max potential 14634
```

```cpp
// One corner of the band |i-j|<=2, K diagonal layers, any empty cells.
// usage: band2 K wa wb F maxsweeps tips [empty cells as row,col ...]
// wa,wb = weights of crossings at offset 0 and 1. tips=1 lets the beam use the
// outer ends of the band, as on a real board. Keeps 2^(number of mirrors) states.
#include <bits/stdc++.h>
using namespace std; typedef uint32_t u; typedef long long ll;
int main(int c,char**v){
 int K=atoi(v[1]);ll wa=atoi(v[2]),wb=atoi(v[3]),F=atoll(v[4]);int maxit=atoi(v[5]),tips=atoi(v[6]);
 set<pair<int,int>> em;for(int i=7;i<c;i++){int y,x;if(sscanf(v[i],"%d,%d",&y,&x)!=2)return 2;em.insert({y,x});}
 map<pair<int,int>,int> id;vector<pair<int,int>> cell;vector<u> bit;int n=0;
 for(int m=0;m<K;m++)for(int a=0;a<3;a++)for(int s=0;s<(a?2:1);s++){
  pair<int,int>p=s?make_pair(m+a,m):make_pair(m,m+a);id[p]=cell.size();cell.push_back(p);bit.push_back(em.count(p)?0:1u<<n++);}
 int Y[]={1,0,-1,0},X[]={0,1,0,-1}; // travel: 0 down 1 right 2 up 3 left
 // side: -1 forbidden, 0 free tip, 1/2 outer offset 0/1, 3/4 inner offset 0/1
 auto side=[&](int y,int x,int d){int q=y+Y[d],p=x+X[d];
  if(q<0||p<0){int o=q<0?x:y;return o<2?1+o:-1;}
  if(q>=K&&p>=K){int o=d==0?p-K:q-K;return 3+o;}
  return d<2&&tips?0:-1;};
 vector<array<int,4>> nx(cell.size());struct P{int i,d,s;};vector<P> in;
 for(int i=0;i<(int)cell.size();i++)for(int d=0;d<4;d++){auto p=cell[i];auto it=id.find({p.first+Y[d],p.second+X[d]});
  if(it!=id.end())nx[i][d]=it->second;else{int s=side(p.first,p.second,d);nx[i][d]=-2-s;if(s>=0)in.push_back({i,(d+2)%4,s});}}
 ll g[5]={0,-F*wa,-F*wb,wa,wb};u N=1u<<n;vector<u> b(N+1),e;
 for(u s=0;s<N;s++){b[s]=e.size();for(auto&P:in){u t=s;int i=P.i,d=P.d;
  while(i>=0){if(bit[i]){d=t&bit[i]?3-d:d^1;t^=bit[i];}i=nx[i][d];} // bit 0 = backslash, 1 = slash
  int q=-2-i;if(q>=0)e.push_back(t|u(P.s*5+q)<<n);}}
 b[N]=e.size();printf("mirrors %d transitions %zu\n",n,e.size());
 // good update order: transitions that touch no outer side
 vector<ll> h(N);vector<unsigned char> deg(N);vector<u> o;vector<bool> z(N);
 auto ok=[&](u x){int a=x/5,q=x%5;return(a==0||a>2)&&(q==0||q>2);};
 for(u x:e)if(ok(x>>n))deg[x&(N-1)]++;
 for(u s=0;s<N;s++)if(!deg[s])o.push_back(s);
 for(size_t i=0;i<o.size();i++)for(u j=b[o[i]];j<b[o[i]+1];j++)if(ok(e[j]>>n)&&!--deg[e[j]&(N-1)])o.push_back(e[j]&(N-1));
 for(u x:o)z[x]=1;
 for(u s=0;s<N;s++)if(!z[s])o.push_back(s);
 reverse(o.begin(),o.end());
 vector<int> f(N,-1);
 for(int it=1;it<=maxit;it++){u ch=0;ll mx=0;
  for(u s:o){for(u j=b[s];j<b[s+1];j++){u x=e[j]>>n;ll w=h[e[j]&(N-1)]+g[x/5]+g[x%5];if(w>h[s]){h[s]=w;f[s]=j;ch++;}}mx=max(mx,h[s]);}
  if(!ch){printf("PASS max potential %lld\n",mx);return 0;}
  if(it%5==0||it<5){vector<int> seen(N,-1);
   for(u s=0;s<N;s++)if(seen[s]<0){u j=s;while(seen[j]<0&&f[j]>=0)seen[j]=s,j=e[f[j]]&(N-1);
    if(f[j]<0||seen[j]!=(int)s)continue;
    ll A[5]={},t=0;u i=j;do{u x=e[f[i]]>>n;A[x/5]++;A[x%5]++;t+=g[x/5]+g[x%5];i=e[f[i]]&(N-1);}while(i!=j);
    if(t>0){printf("FAIL closed history: outer (%lld,%lld) inner (%lld,%lld)\n",A[1],A[2],A[3],A[4]);return 0;}}}
 }
 puts("UNDECIDED");}
```

## Rules

- Label every statement PROVED, CHECKED, EVIDENCE or GUESS.
- A check counts only if you ran the code and show its real output. Never invent results.
- Before claiming a proof, attack it. Test each inequality on thousands of random boards and on the boards above. Make sure it does not forbid any known score.
- If you do not solve it, say so plainly. A precise lemma, or a clear reason why an idea fails, is useful. A false proof is not.

## Finish with

1. The answer in three sentences.
2. Full statements and proofs of everything you proved.
3. Complete code that runs, with its real output.
4. What failed and why.
5. The exact step that is still missing.
