#include "codec.c"
#include <stdio.h>
#include <assert.h>
static void store(U *p,W v){for(int i=0;i<4;i++){p[i]=(U)v;v>>=8;}}
int main(int argc,char **argv){
 for(int i=1;i<argc;i++){
  FILE *fp=fopen(argv[i],"rb"); assert(fp);
  fseek(fp,0,SEEK_END);size_t n=ftell(fp);rewind(fp);U *src=malloc(n);
  assert(fread(src,1,n,fp)==n);fclose(fp);
  W w=word(src+4),h=word(src+8),c=word(src+12),k=word(src+24),count=word(src+16),group=word(src+20);
  W cap=(c==1?218:N)*sizeof(Model),size=w*h*c;
  U *tables=malloc(cap),*ref=calloc(1,size),*out=calloc(1,size*4);
  assert(!cascade_models(w,h,n-1,src,k,tables,cap));
  assert(!cascade_models(w,h,n,src,k,tables,cap-1));
  W old=word(src+28);store(src+28,k-1);store(src+k-4,checksum(src,k-4));
  assert(!cascade_models(w,h,n,src,k,tables,cap));
  store(src+28,old);store(src+k-4,checksum(src,k-4));
  assert(cascade_models(w,h,n,src,k,tables,cap));
  for(W j=0;j<count;j+=group){
   W key=j+group/2;if(key>=count)key=count-1;
   W a=word(src+24+key*4),b=word(src+28+key*4);
   assert(cascade_packet(w,h,c,1,src+a,b-a,tables,cap,NULL,0,ref,size));
   assert(!cascade_packet(w,h,c,1,src+a,b-a-1,tables,cap,NULL,0,ref,size));
   if(c==1)assert(cascade_expand(ref,size,out,size*4));
   if(j==key)continue;
   a=word(src+24+j*4);b=word(src+28+j*4);
   assert(cascade_packet(w,h,c,0,src+a,b-a,tables,cap,ref,size,out,size));
   assert(!cascade_packet(w,h,c,0,src+a,b-a,tables,cap,ref,size-1,out,size));
   src[a+2]^=1;
   assert(!cascade_packet(w,h,c,0,src+a,b-a,tables,cap,ref,size,out,size));
  }
  printf("%s PASS\n",argv[i]);free(out);free(ref);free(tables);free(src);
 }
}
