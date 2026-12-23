set -e; cd "$(dirname "$0")"
T=$(ls /usr/lib/linux-tools*/bpftool /usr/sbin/bpftool 2>/dev/null | head -1)
[ -f vmlinux.h ] || $T btf dump file /sys/kernel/btf/vmlinux format c > vmlinux.h
clang -O2 -g -target bpf -D__TARGET_ARCH_x86 -I. -I/usr/include/x86_64-linux-gnu -c ledger.bpf.c -o ledger.bpf.o
$T gen skeleton ledger.bpf.o > ledger.skel.h
gcc -O2 ledger.c -o ledger -lbpf -lelf -lz
