import sys
def tr(b):  # transpose: chars unchanged
    n = len(b); return [''.join(b[j][i] for j in range(n)) for i in range(n)]
def lr(b):  # mirror left-right: swap chars
    return [row[::-1].translate(str.maketrans('\\/', '/\\')) for row in b]
def orients(b):
    out = []; cur = list(b)
    for k in range(4):
        for x in (cur, lr(cur)):
            if x not in out: out.append(x)
        # rotate 90 = transpose then lr
        cur = lr(tr(cur))
    return out
if __name__ == '__main__':
    b = sys.argv[1].split('|')
    for o in orients(b):
        print('|'.join(o))
