
def merge(iv):
    """Merge overlapping or touching intervals; input order must not matter; input must not be changed."""
    iv.sort()
    out = []
    for a, b in iv:
        if out and a < out[-1][1]:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out

def total(iv):
    return sum(b - a for a, b in iv)
