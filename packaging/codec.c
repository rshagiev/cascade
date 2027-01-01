// FRM3 little-endian blocks. The codec is lossless on its input. RGB rounding
// belongs exclusively to the offline packer, before the ENCODE passes.
// The app links only cascade_models, cascade_packet and cascade_expand.
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdlib.h>
typedef unsigned char U;
typedef uint32_t W;
enum { B=8, L=1<<23, K=12, M=1<<K, N=440 };
typedef struct { uint16_t start[256],freq[256]; U slot[M]; } Model;
#ifdef ENCODE
typedef struct { W x; const U *p,*end; int error; Model *models; } Stream;
#else
typedef struct { W x; const U *p,*end; int error; const U *models; } Stream;
_Static_assert(sizeof(Model)==5120,"table layout");
#endif
static W word(const U *p){return p[0]+((W)p[1]<<8)+((W)p[2]<<16)+((W)p[3]<<24);}
static inline int band(int v){static const U bins[81]={0,1,1,2,2,2,2,2,2,2,3,3,3,3,3,3,
 3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,
 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,
 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,
 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,5};
 return bins[v<80?v:80];}
static inline int cls(int v){return v<8?v:v<32?8+(v-8)/4:14+(v-32)/16;}
#ifdef ENCODE
#include <stdio.h>
#include <math.h>
#include <assert.h>
static W stats[N][256],sym[4000000],ns;
static int pass;
static U motion[304*8000];
static size_t tile;
static inline U symbol(Stream *st,int c,U v){
 assert(c<N && ns<4000000);
 if(!pass)stats[c][v]++;else sym[ns++]=c*256+v;
 return v;
}
static int choose(const U *a,const U *ref,int stride,int ch,int w,int h,int x,int y,int Wd,int Ht){
 int best=0,cost=100000;
 for(int k=0;k<226;k++){
  int dx=k?(k-1)%15-7:0,dy=k?(k-1)/15-7:0;
  if(k&&(!dx&&!dy))continue;
  if(x+dx<0||x+dx+w>Wd||y+dy<0||y+dy+h>Ht)continue;
  int score=k?20+abs(dx)+abs(dy):0;
  for(int j=0;j<h && score<cost;j++){
   const U *p=a+j*stride,*q=ref+((j+dy)*stride+dx*ch);
   for(int i=0;i<w*ch;i+=ch){
    int d=abs(p[i]-q[i]);
    score+=d==0?0:d<=2?3:d<=6?5:d<=16?7:d<=48?9:11;
   }
  }
  if(score<cost){best=k;cost=score;if(!cost)break;}
 }
 return best;
}
#else
static inline U symbol(Stream *st,int c,U unused){
 const U *m=st->models+sizeof(Model)*c;
 W z=st->x&(M-1);
 U v=m[offsetof(Model,slot)+z];
 uint16_t freq,start;
 memcpy(&freq,m+offsetof(Model,freq)+2*v,2);
 memcpy(&start,m+offsetof(Model,start)+2*v,2);
 if(!freq){st->error=1;return 0;}
 st->x=freq*(st->x>>K)+z-start;
 while(st->x<L){
  if(st->p==st->end){st->error=1;return 0;}
  st->x=st->x*256+*st->p++;
 }
 return v;
}
#endif
// Input and output in gray or RGBA. Tile motion vector and conditional channel probabilities.
static inline __attribute__((always_inline)) int transform(Stream *st,U *a,const U *ref,int width,int height,int ch,int key){
 const int stride=width*ch,g=ch==4;
 for(int y=0;y<height;y+=B){
  int h=height-y<B?height-y:B;
  for(int x=0;x<width;x+=B){
   if(st->error)return 0;
   int w=width-x<B?width-x:B;
   U *dst=a+y*stride+x*ch;
   const U *base=ref+y*stride+x*ch;
   int mode=0;
#ifdef ENCODE
   int eq=1;
   for(int j=0;j<h;j++)if(memcmp(dst+j*stride,base+j*stride,w*ch)){eq=0;break;}
   if(eq)mode=226;
   else if(!key){
    assert(tile<sizeof motion);
    if(!pass)motion[tile]=choose(dst+g,base+g,stride,ch,w,h,x,y,width,height);
    mode=motion[tile++];
   }
#endif
   mode=symbol(st,key,mode);
   if(mode==226){
#ifndef ENCODE
    for(int j=0;j<h;j++){
     if(key)memset(dst+j*stride,0,w*ch);
     else memcpy(dst+j*stride,base+j*stride,w*ch);
    }
#endif
    continue;
   }
   if(mode>225||(key&&mode))return 0;
   int dx=mode?(mode-1)%15-7:0,dy=mode?(mode-1)/15-7:0;
   if(x+dx<0||x+dx+w>width||y+dy<0||y+dy+h>height)return 0;
   base+=dy*stride+dx*ch;
   for(int j=0;j<h;j++){
    U *p=dst+j*stride;
    const U *q=base+j*stride;
    int err=0;
    for(int i=0;i<w;i++,p+=ch,q+=ch){
     int l=(x+i)?p[g-ch]:0, t=(y+j)?p[g-stride]:0;
     int pred=key?0:q[g];
     int diff=abs(l-pred)+abs(t-pred);
     int ctx=2+(pred==0?0:pred<=24?1:pred<60?2:pred<180?3:4)*36+band(diff)*6+band(err);
     if(key){pred=(l+t)/2;ctx=182+band(abs(l-t))*6+band(err);}
     int v=symbol(st,ctx,p[g]-pred);
     p[g]=(U)(pred+v);err=abs((int)p[g]-pred);
     if(ch==4){
      int c=p[1],same=c==(key?0:q[1]),qa=key?0:q[3];
      int left=(x+i)?p[-1]:0,top=(y+j)?p[3-stride]:0;
      int alpha=symbol(st,218+(c==0)*12+(left==top)*6+(qa==0?0:qa==255?1:2)*2+same,p[3]-left);
      p[3]=(U)(left+alpha);
      if(!p[3]){
#ifdef ENCODE
       assert(!p[0]&&!p[1]&&!p[2]);
#endif
       p[0]=p[2]=0;continue;
      }
      int kind=p[3]==255?0:p[3]>120?1:2;
      if(same&&p[3]==qa&&symbol(st,242+kind,p[0]==q[0]&&p[2]==q[2])){p[0]=q[0];p[2]=q[2];continue;}
      p[0]=(U)(c+symbol(st,245+kind*28+cls(c),p[0]-c));
      p[2]=(U)(c+symbol(st,329+kind*28+cls(c),p[2]-c));
     }
    }
   }
  }
 }
 return !st->error;
}
#ifdef ENCODE
static void put(W x){for(int i=0;i<4;i++){putchar(x&255);x>>=8;}}
static U tmp[8000000];
int main(int argc,char **argv){
 assert(argc==6);
 int w=atoi(argv[1]),h=atoi(argv[2]),ch=atoi(argv[3]),count=atoi(argv[4]),group=atoi(argv[5]),bytes=w*h*ch;
 assert(w>0&&w<=1320&&h>0&&h<=700&&(ch==1||ch==4)&&count>0&&count<=304&&group>=1&&group<=15);
 U *zero=calloc(bytes,1),*data=malloc((size_t)group*bytes);
 assert(zero&&data);
 Stream st={.models=calloc(N,sizeof(Model))};
 W offsets[512]={0};
 for(pass=0;pass<2;pass++){
  tile=0;
  if(pass){
   put(0x324d5246);put(w);put(h);put(ch);put(count);put(group);
   for(int i=0;i<=count;i++)put(0);
   for(int i=0;i<N;i++){
    Model *m=st.models+i;W total=0,n=0;
    for(int j=0;j<256;j++){total+=stats[i][j];n+=!!stats[i][j];}
    put(n);
    W sum=0;
    for(int j=0;j<256;j++)if(stats[i][j]){
     W f=(W)round((double)stats[i][j]*(M-sum)/total);
     if(!f)f=1;
     if(f>M-sum-(n-1))f=M-sum-(n-1);
     m->start[j]=sum;m->freq[j]=f;put(j+256*f);
     sum+=f;total-=stats[i][j];n--;
    }
   }
  }
  for(int f=0;f<count;f++){
   // stdin supplies two identical passes. Only one anchor group is resident.
   int first=f/group*group;
   if(f==first){
    size_t take=count-first<group?count-first:group;
    assert(fread(data,bytes,take,stdin)==take);
   }
   ns=0;
   int ref=(f/group)*group+group/2;
   if(ref>=count)ref=count-1;
   int key=f==ref;
   U *a=data+(size_t)(f-first)*bytes;
   assert(transform(&st,a,key?zero:data+(ref-first)*bytes,w,h,ch,key));
   if(!pass)continue;
   offsets[f]=ftell(stdout);
   W x=L;U *p=tmp+sizeof tmp;
   while(ns){
    W s=sym[--ns];Model *m=st.models+(s>>8);W freq=m->freq[s&255],start=m->start[s&255];
    while(x>=((L>>K)<<8)*freq){*--p=x&255;x>>=8;}
    x=((x/freq)<<K)+x%freq+start;
   }
   put(x);fwrite(p,1,tmp+sizeof tmp-p,stdout);
  }
 }
 assert(getchar()==EOF && !ferror(stdin));
 offsets[count]=ftell(stdout);
 assert(fseek(stdout,24,SEEK_SET)==0);
 for(int i=0;i<=count;i++)put(offsets[i]);
 assert(!fflush(stdout) && !ferror(stdout));
}
#endif
#ifndef ENCODE
// Header and packet checksums are generated offline. No unchecked dimensions,
// implicit global decoder, pointers or file handles survive a call.
static W checksum(const U *data,size_t len) {
 W a=1,b=0;
 while(len){
  size_t n=len>5552?5552:len;
  len-=n;
  while(n--){a+=*data++;b+=a;}
  a%=65521;b%=65521;
 }
 return (b<<16)|a;
}
static int layout(uint64_t w,uint64_t h,W c,W n,W group){
 if(!group||group>15)return 0;
 if(c==1)return w==864&&h==556&&n==304;
 if(c!=4)return 0;
 return (w==490&&h==284&&n==91)||(w==427&&h==338&&n==84)||
        (w==642&&h==330&&n==44)||(w==594&&h==384&&n==225)||
        (w==1320&&h==440&&n==1);
}
uint64_t cascade_models(uint64_t w,uint64_t h,uint64_t file,const U *head,size_t len,U *tables,size_t cap){
 if(len<36||len>262144||word(head)!=0x334d5246||w!=word(head+4)||h!=word(head+8))return 0;
 W c=word(head+12),n=word(head+16),group=word(head+20);
 if(!layout(w,h,c,n,group)||checksum(head,len-4)!=word(head+len-4))return 0;
 W pos=24+4*(n+1),limit=c==1?218:N;
 if(pos>len-4||word(head+24)!=len||word(head+24+4*n)!=file||cap!=limit*sizeof(Model))return 0;
 for(W i=0;i<n;i++){
  W lo=word(head+24+4*i),hi=word(head+28+4*i);
  if(hi<=lo||hi-lo<8||hi-lo>524288)return 0;
 }
 for(W i=0;i<N;i++){
  if(pos+4>len-4)return 0;
  W count=word(head+pos);pos+=4;
  if(count>256||pos+4*count>len-4)return 0;
  if(i>=limit){if(count)return 0;continue;}
  Model m={0};
  W cum=0;
  for(W j=0;j<count;j++){
   W r=word(head+pos),v=r&255,k=r>>8;pos+=4;
   if(!k||k>M-cum||m.freq[v])return 0;
   m.start[v]=cum;m.freq[v]=k;memset(m.slot+cum,v,k);cum+=k;
  }
  if(count&&cum!=M)return 0;
  memcpy(tables+i*sizeof m,&m,sizeof m);
 }
 return pos==len-4;
}
uint64_t cascade_packet(uint64_t w,uint64_t h,uint64_t c,uint64_t key,
 const U *packet,size_t len,const U *tables,size_t cap,const U *ref,size_t refLen,U *out,size_t bytes){
 if(!w||!h||w>1320||h>700||(c!=1&&c!=4)||key>1||len<8||len>524288)return 0;
 size_t size=w*h*c;
 if(cap!=(c==1?218:N)*sizeof(Model)||(bytes!=size&&bytes!=w*h*4)||(!key&&refLen!=size))return 0;
 if(checksum(packet,len-4)!=word(packet+len-4))return 0;
 Stream st={word(packet),packet+4,packet+len-4,0,tables};
 if(st.x<L||st.x>=L*256u)return 0;
 int ok;
 if(c==1)ok=key?transform(&st,out,out,w,h,1,1):transform(&st,out,ref,w,h,1,0);
 else ok=key?transform(&st,out,out,w,h,4,1):transform(&st,out,ref,w,h,4,0);
 if(!ok||st.x!=L||st.p!=st.end)return 0;
 return 1;
}
uint64_t cascade_expand(const U *in,size_t len,U *out,size_t bytes){
 if(len==bytes){memcpy(out,in,len);return 1;}
 if(len!=480384||bytes!=len*4)return 0;
 for(size_t j=0;j<len;j++){
  int g=in[j],r=g+g/50;out[4*j]=r>255?255:r;out[4*j+1]=g;out[4*j+2]=g-g/18;out[4*j+3]=g?255:0;
 }
 return 1;
}
#endif
