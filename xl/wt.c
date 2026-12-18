// exact single-machine total weighted tardiness by subset DP. stdin: n then n lines "p d w". stdout: opt and order.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
int main(){int n;scanf("%d",&n);int p[32],d[32],w[32];for(int i=0;i<n;i++)scanf("%d %d %d",&p[i],&d[i],&w[i]);
 size_t N=(size_t)1<<n; int32_t*f=malloc(N*4); uint8_t*arg=malloc(N); int16_t*C=malloc(N*2);
 C[0]=0; for(size_t S=1;S<N;S++){size_t low=S&-S; int j=__builtin_ctzll(S); C[S]=C[S^low]+p[j];}
 f[0]=0; for(size_t S=1;S<N;S++){int cs=C[S]; int32_t best=INT32_MAX; int bj=-1; size_t T=S;
  while(T){int j=__builtin_ctzll(T); size_t low=T&-T; T^=low; int late=cs-d[j]; int32_t v=f[S^low]+(late>0?w[j]*late:0); if(v<best){best=v;bj=j;}}
  f[S]=best; arg[S]=bj;}
 printf("%d\n",f[N-1]); int ord[32],k=0; size_t S=N-1; while(S){int j=arg[S]; ord[k++]=j; S^=(size_t)1<<j;}
 for(int i=k-1;i>=0;i--)printf("%d ",ord[i]); printf("\n"); return 0;}
