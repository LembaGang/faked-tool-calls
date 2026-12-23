
import sys, random
def pairs(xs, target):
    """count pairs i<j with xs[i]+xs[j]==target"""
    c = 0
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] + xs[j] == target: c += 1
    return c
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    r = random.Random(1); xs = [r.randrange(1000) for _ in range(n)]
    print(pairs(xs, 1000))
