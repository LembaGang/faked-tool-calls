
import threading, queue, random, time, sys
q = queue.Queue(maxsize=4); done = queue.Queue(maxsize=4)
def worker():
    while True:
        x = q.get()
        if x is None: return
        time.sleep(random.random() / 200); done.put(x * x)
def main(n=40):
    ws = [threading.Thread(target=worker) for _ in range(4)]
    for w in ws: w.start()
    for i in range(n): q.put(i)
    for w in ws: q.put(None)
    out = [done.get() for _ in range(n)]
    for w in ws: w.join()
    print(sum(out))
main()
