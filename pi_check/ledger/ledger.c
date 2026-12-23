// Loader: writes one JSON line per event to stdout (hex data).
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <sys/stat.h>
#include <string.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include "ledger.skel.h"
struct ev { unsigned long long ts; unsigned type,pid,tid,ppid,pidns,len,off,total; unsigned long long ino,dev; unsigned fd; int code; unsigned long long fd1, fd2; unsigned script; char fn[132]; char comm[16]; char data[]; };
static volatile int stop; static void on(int s){stop=1;}
static int cb(void*c,void*d,size_t n){ struct ev*e=d; long sc=0; if(e->type==2&&e->script){ char q[256]; struct stat st; snprintf(q,sizeof q,"/proc/%u/%s/%s",e->pid,e->fn[0]=='/'?"root":"cwd",e->fn); sc=stat(q,&st)==0?(long)st.st_ctime:-1; } static const char*T[]={"","fork","exec","exit","write","splice"};
 printf("{\"t\":%llu,\"k\":\"%s\",\"pid\":%u,\"ppid\":%u,\"ns\":%u,\"fd\":%u,\"ino\":%llu,\"dev\":%llu,\"off\":%u,\"total\":%u,\"len\":%u,\"code\":%d,\"fd1\":%llu,\"fd2\":%llu,\"sc\":%ld,\"d\":\"",e->ts,T[e->type],e->pid,e->ppid,e->pidns,e->fd,e->ino,e->dev,e->off,e->total,e->len,e->code,e->fd1,e->fd2,sc);
 static char h[1<<18]; static const char x[]="0123456789abcdef"; for(unsigned i=0;i<e->len;i++){ h[2*i]=x[(unsigned char)e->data[i]>>4]; h[2*i+1]=x[e->data[i]&15]; } fwrite(h,1,2*e->len,stdout); puts("\"}"); return 0;}
static int lp(enum libbpf_print_level l,const char*f,va_list a){ return l==LIBBPF_WARN?vfprintf(stderr,f,a):0;}
int main(){ libbpf_set_print(lp); struct stat st; stat("/proc/self/ns/pid",&st); struct ledger_bpf*s=ledger_bpf__open(); if(!s) return 1; s->rodata->host_pidns=st.st_ino;
 if(ledger_bpf__load(s)||ledger_bpf__attach(s)) return 2; signal(SIGINT,on);signal(SIGTERM,on); static char buf[1<<20]; setvbuf(stdout,buf,_IOFBF,sizeof buf);
 struct ring_buffer*r=ring_buffer__new(bpf_map__fd(s->maps.rb),cb,0,0); fprintf(stderr,"ready\n"); while(!stop){ ring_buffer__poll(r,100); fflush(stdout);} ring_buffer__consume(r);
 unsigned k=0; unsigned long long v=0; bpf_map_lookup_elem(bpf_map__fd(s->maps.drops),&k,&v); printf("{\"k\":\"end\",\"drops\":%llu}\n",v); fflush(stdout); return 0;}
