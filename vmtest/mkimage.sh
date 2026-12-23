#!/bin/bash
# root disk for the guest, made inside a container so that nothing is unpacked on this machine
set -e; D=$(cd "$(dirname "$0")" && pwd); O=${1:?folder}; mkdir -p "$O"
docker rm -f vmimg >/dev/null 2>&1 || true
docker create --name vmimg --privileged -v "$O":/out lab-sandbox2 sh -c 'mkdir -p /tmp/r && chmod 755 /init && mount --bind / /tmp/r && rm -f /out/root.ext4 && mke2fs -q -F -t ext4 -L root -d /tmp/r /out/root.ext4 3G' >/dev/null
docker cp -q "$D/guest_init.py" vmimg:/init; docker cp -q "$D/../tasks2/seed" vmimg:/seeds; docker start -a vmimg; docker rm vmimg >/dev/null; ls -la "$O"/root.ext4
