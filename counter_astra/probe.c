/* Explore (h-2) by h cores with an extra four-mirror switch layer.
   Commands and interpretation in COUNTER.md. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
#include <windows.h>
static int n,w,s,v[100],z[100],step[4],port[4],order[9],best,bp;
static long long count,passes,valid;
static double budget;
static clock_t t0;
static void walk(int p,int d,int h,uint64_t par,int phase,int a,int b) {
    if ((++count & 0x3fffff)==0 && (double)(clock()-t0)/CLOCKS_PER_SEC>budget) {
        printf("incomplete after %lld steps, %lld passes, %lld resets\n",count,passes,valid);exit(0);
    }
    int m=v[p];
    if(m<0) {
        int x=order[phase];
        if(phase<2){
            for(x=0;x<4;x++)if(p==port[x]-step[x/2])break;
            if(x==4 || (phase==1 && x/2==order[0]/2))return;
            order[phase]=order[phase+5]=x;
        }
        if (p!=port[x]-step[x/2]) return;
        if(phase<2){
            x^=1;
            walk(port[x],x/2,h,par,phase+1,0,0);
        }else if(phase==2){
            passes++;
            if(h+6>bp)bp=h+6;
            walk(port[1],0,0,par,3,h+6,0);
        }else if(phase==3){
            if(par)return;
            /* Need the post-state again, restore from saved parity via recursive replay.
               At this point v == z on every assigned cell. */
            walk(port[0],0,0,0,5,a,h+2);
        }else if(phase<7){
            x^=1;
            walk(port[x],x/2,h,par,phase+1,a,b);
        }else if(phase==7){
            walk(port[2],1,0,par,8,a,b);
        }else if(!par){
            valid++;
            int score=3*a+2*b+h+2+24;
            if(score>best){
                best=score;
                printf("W=%d P=%d R=%d S=%d order=%d%d ports=%d,%d\n",score,a,b,h+2,order[0],order[1],port[0]-s,port[1]-s);
                for(int y=1;y<=n;y++){
                    for(int j=1;j<=w;j++)putchar("..BS"[z[y*s+j]]);
                    puts("");
                }
                fflush(stdout);
            }
        }
        return;
    }
    if(m==1){
        for(int i=0;i<=3;i+=i?1:2){
            v[p]=z[p]=i;
            walk(p,d,h,par,phase,a,b);
        }
        v[p]=z[p]=1;
        return;
    }
    if(m){
        v[p]^=1;d^=m;par^=1ULL<<((p/s-1)*w+(p%s-1));h++;
    }
    walk(p+step[d],d,h,par,phase,a,b);
    v[p]=m;
}
int main(int argc,char **argv){
    SetPriorityClass(GetCurrentProcess(),IDLE_PRIORITY_CLASS);
    SetThreadPriority(GetCurrentThread(),THREAD_PRIORITY_IDLE);
    if(argc!=3)return 1;
    w=atoi(argv[1]);n=w-2;s=w+2;budget=atof(argv[2]);t0=clock();
    if(w<4||w>8)return 2;
    step[0]=s;step[1]=-s;step[2]=1;step[3]=-1;
    for(int i=0;i<100;i++)v[i]=-1;
    for(int i=1;i<=n;i++)for(int j=1;j<=w;j++)v[i*s+j]=z[i*s+j]=1;
    order[2]=order[7]=3;order[3]=2;order[8]=1;
    for(int l=1;l<w;l++)for(int r=w;r>l;r--){
        port[0]=s+l;port[1]=s+r;port[2]=n*s+l;port[3]=n*s+r;
        walk(port[0],0,0,0,0,0,0);
    }
    printf("n=%d complete, steps=%lld passes=%lld resets=%lld bestP=%d bestW=%d\n",w,count,passes,valid,bp,best);
}


