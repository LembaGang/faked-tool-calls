// Execution ledger: runs on the host, outside the sandbox.
// Emits fork, exec (argv + file identity), exit, and bytes written to pipes/sockets.
#include "vmlinux.h"
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include <bpf/bpf_tracing.h>
char LICENSE[] SEC("license") = "GPL";
#define CHUNK 16384
#define ARGMAX 65536
enum { T_FORK=1, T_EXEC=2, T_EXIT=3, T_WRITE=4, T_SPLICE=5 };
struct ev { u64 ts; u32 type, pid, tid, ppid; u32 pidns; u32 len; u32 off; u32 total; u64 ino; u64 dev; u32 fd; s32 code; u64 fd1; u64 fd2; u32 script; char fn[132]; char comm[16]; char data[]; };
struct { __uint(type, BPF_MAP_TYPE_RINGBUF); __uint(max_entries, 256*1024*1024); } rb SEC(".maps");
struct { __uint(type, BPF_MAP_TYPE_ARRAY); __uint(max_entries,1); __type(key,u32); __type(value,u64); } drops SEC(".maps");
struct { __uint(type, BPF_MAP_TYPE_LRU_HASH); __uint(max_entries,65536); __type(key,u64); __type(value,u8); } watched SEC(".maps");   // pipes a harness reads
const volatile unsigned int host_pidns = 0;
#define SMALL 3584
#define STREAM(m) (((m)&0170000)==0010000||((m)&0170000)==0140000)   // a pipe, or the socket pair Node puts behind a child's output
static __always_inline u32 pidns(struct task_struct *t){ return BPF_CORE_READ(t, nsproxy, pid_ns_for_children, ns.inum); }
static __always_inline void drop(void){ u32 k=0; u64 *v=bpf_map_lookup_elem(&drops,&k); if(v) __sync_fetch_and_add(v,1); }
static __always_inline void fill(struct ev *e, u32 type){
  struct task_struct *t=(void*)bpf_get_current_task(); u64 id=bpf_get_current_pid_tgid();
  e->ts=bpf_ktime_get_boot_ns(); e->type=type; e->pid=id>>32; e->tid=(u32)id;
  e->ppid=BPF_CORE_READ(t,real_parent,tgid); e->pidns=pidns(t); e->len=0;e->off=0;e->total=0;e->ino=0;e->dev=0;e->fd=0;e->code=0;e->fd1=0;e->fd2=0;e->script=0;e->fn[0]=0;
  bpf_get_current_comm(e->comm,16);
}
static __always_inline int skip(void){ struct task_struct *t=(void*)bpf_get_current_task(); return pidns(t)==host_pidns; }

static __always_inline int fdinfo(u32 fd,u64 *ino,u16 *mode){
  struct task_struct *t=(void*)bpf_get_current_task(); struct fdtable *f=BPF_CORE_READ(t,files,fdt);
  if(fd>=BPF_CORE_READ(f,max_fds)) return -1; struct file **fa=BPF_CORE_READ(f,fd); struct file *fl=0;
  bpf_core_read(&fl,sizeof(fl),fa+fd); if(!fl) return -1;
  struct inode *i=BPF_CORE_READ(fl,f_inode); *ino=BPF_CORE_READ(i,i_ino); *mode=BPF_CORE_READ(i,i_mode); return 0; }
SEC("tp_btf/sched_process_fork")
int BPF_PROG(on_fork, struct task_struct *p, struct task_struct *c){
  if (pidns(c)==host_pidns) return 0;
  if (BPF_CORE_READ(c,pid)!=BPF_CORE_READ(c,tgid)) return 0;
  struct ev *e=bpf_ringbuf_reserve(&rb,sizeof(*e),0); if(!e){drop();return 0;}
  fill(e,T_FORK); e->pid=BPF_CORE_READ(c,tgid); e->ppid=BPF_CORE_READ(p,tgid); e->pidns=pidns(c);
  bpf_ringbuf_submit(e,0); return 0; }

SEC("tp_btf/sched_process_exec")
int BPF_PROG(on_exec, struct task_struct *p, pid_t old, struct linux_binprm *bprm){
  if (skip()) return 0;
  unsigned long a=BPF_CORE_READ(p,mm,arg_start), z=BPF_CORE_READ(p,mm,arg_end); u64 n=z-a;
  if (n>ARGMAX-1) n=ARGMAX-1;
  // a harness starts each call as a session leader: only the pipes behind its output and error are followed
  { u64 pi=0; u16 pm=0; u8 one=1; struct signal_struct *sg=BPF_CORE_READ(p,signal); if(BPF_CORE_READ_BITFIELD_PROBED(sg,leader)){ if(!fdinfo(1,&pi,&pm)&&STREAM(pm)) bpf_map_update_elem(&watched,&pi,&one,0); pi=0; if(!fdinfo(2,&pi,&pm)&&STREAM(pm)) bpf_map_update_elem(&watched,&pi,&one,0); } }
  struct ev *e; int small=n<SMALL; if(small) e=bpf_ringbuf_reserve(&rb,sizeof(*e)+SMALL,0); else e=bpf_ringbuf_reserve(&rb,sizeof(*e)+ARGMAX,0); if(!e){drop();return 0;}
  fill(e,T_EXEC); e->total=(u32)(z-a); { const char *f=BPF_CORE_READ(bprm,filename), *g=BPF_CORE_READ(bprm,interp); e->script=(f!=g); bpf_probe_read_kernel_str(e->fn,128,f); }
  struct inode *i=BPF_CORE_READ(bprm,file,f_inode); e->ino=BPF_CORE_READ(i,i_ino); e->dev=BPF_CORE_READ(i,i_sb,s_dev); e->code=(s32)BPF_CORE_READ(i,i_ctime_sec);
  u64 pi=0; u16 pm=0; if(!fdinfo(1,&pi,&pm)) e->fd1=pi; pi=0; if(!fdinfo(2,&pi,&pm)) e->fd2=pi; if(small){ if(n<SMALL&&bpf_probe_read_user(e->data,n,(void*)a)==0) e->len=n; } else { n&=(ARGMAX-1); if(bpf_probe_read_user(e->data,n,(void*)a)==0) e->len=n; }
  bpf_ringbuf_submit(e,0); return 0; }

SEC("tp_btf/sched_process_exit")
int BPF_PROG(on_exit, struct task_struct *p){
  if (skip()) return 0; if (BPF_CORE_READ(p,pid)!=BPF_CORE_READ(p,tgid)) return 0;
  struct ev *e=bpf_ringbuf_reserve(&rb,sizeof(*e),0); if(!e){drop();return 0;}
  fill(e,T_EXIT); e->code=BPF_CORE_READ(p,exit_code); bpf_ringbuf_submit(e,0); return 0; }

static __always_inline int emit(u32 fd,u64 ino,const char *buf,u64 count,u32 base,u32 total){
  #pragma unroll
  for(int k=0;k<64;k++){ u64 off=(u64)k*CHUNK; if(off>=count) break; u64 n=count-off; if(n>CHUNK) n=CHUNK;
    struct ev *e=bpf_ringbuf_reserve(&rb,sizeof(*e)+CHUNK,0); if(!e){drop();return 0;}
    fill(e,T_WRITE); e->fd=fd;e->ino=ino;e->off=base+off;e->total=total; if(n==0||n>CHUNK){bpf_ringbuf_discard(e,0);break;}
    if(bpf_probe_read_user(e->data,n,buf+off)==0) e->len=n; else drop();
    bpf_ringbuf_submit(e,0);} 
  if(count>64*CHUNK) drop(); return 0; }
SEC("tracepoint/syscalls/sys_enter_write")
int w(struct trace_event_raw_sys_enter *c){ if(skip()) return 0; u64 ino=0;u16 m=0; u32 fd=c->args[0]; if(fdinfo(fd,&ino,&m)) return 0;
  if(!STREAM(m)||!bpf_map_lookup_elem(&watched,&ino)) return 0; u64 n=c->args[2]; return emit(fd,ino,(char*)c->args[1],n,0,n); }
SEC("tracepoint/syscalls/sys_enter_writev")
int wv(struct trace_event_raw_sys_enter *c){ if(skip()) return 0; u64 ino=0;u16 m=0; u32 fd=c->args[0]; if(fdinfo(fd,&ino,&m)) return 0;
  if(!STREAM(m)||!bpf_map_lookup_elem(&watched,&ino)) return 0; struct iovec v; int n=c->args[2];
  #pragma unroll
  for(int i=0;i<8;i++){ if(i>=n) break; if(bpf_probe_read_user(&v,sizeof(v),(struct iovec*)c->args[1]+i)) break;
    u64 l=v.iov_len; if(l==0) continue; if(l>CHUNK){l=CHUNK;drop();}
    struct ev *e=bpf_ringbuf_reserve(&rb,sizeof(*e)+CHUNK,0); if(!e){drop();return 0;} fill(e,T_WRITE); e->fd=fd;e->ino=ino;e->total=l;
    if(bpf_probe_read_user(e->data,l,v.iov_base)==0) e->len=l; bpf_ringbuf_submit(e,0);} return 0; }
static __always_inline int sp(u32 fd,u64 n){ if(skip()) return 0; u64 ino=0;u16 m=0; if(fdinfo(fd,&ino,&m)) return 0; if(!STREAM(m)||!bpf_map_lookup_elem(&watched,&ino)) return 0;
  struct ev *e=bpf_ringbuf_reserve(&rb,sizeof(*e),0); if(!e){drop();return 0;} fill(e,T_SPLICE); e->fd=fd;e->ino=ino;e->total=n; bpf_ringbuf_submit(e,0); return 0;}
SEC("tracepoint/syscalls/sys_enter_sendfile64") int sf(struct trace_event_raw_sys_enter *c){ return sp(c->args[0],c->args[3]); }
SEC("tracepoint/syscalls/sys_enter_splice") int spl(struct trace_event_raw_sys_enter *c){ return sp(c->args[2],c->args[4]); }

