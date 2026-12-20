"""Technical indicators on plain Python lists. A value is None until there is enough history."""


def sma(xs, n):
    out, s = [None] * len(xs), 0.0
    for i, x in enumerate(xs):
        s += x
        if i >= n:
            s -= xs[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def ema(xs, n):
    out, k, e = [None] * len(xs), 2 / (n + 1), None
    for i, x in enumerate(xs):
        if x is None:
            continue
        e = x if e is None else x * k + e * (1 - k)
        out[i] = e
    # first n-1 values are unreliable
    for i in range(min(n - 1, len(xs))):
        out[i] = None
    return out


def stdev(xs, n):
    out = [None] * len(xs)
    for i in range(n - 1, len(xs)):
        w = xs[i - n + 1:i + 1]
        m = sum(w) / n
        out[i] = (sum((v - m) ** 2 for v in w) / n) ** 0.5
    return out


def rsi(closes, n=14):
    out = [None] * len(closes)
    ag = al = None
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        g, l = max(d, 0), max(-d, 0)
        if i <= n:
            ag = (ag or 0) + g / n
            al = (al or 0) + l / n
            if i < n:
                continue
        else:
            ag = (ag * (n - 1) + g) / n
            al = (al * (n - 1) + l) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def true_range(h, l, c):
    tr = [h[0] - l[0]]
    for i in range(1, len(c)):
        tr.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    return tr


def atr(h, l, c, n=14):
    return ema(true_range(h, l, c), n)


def adx(h, l, c, n=14):
    pdm, mdm = [0.0], [0.0]
    for i in range(1, len(c)):
        up, dn = h[i] - h[i - 1], l[i - 1] - l[i]
        pdm.append(up if up > dn and up > 0 else 0.0)
        mdm.append(dn if dn > up and dn > 0 else 0.0)
    tr = ema(true_range(h, l, c), n)
    sp, sm = ema(pdm, n), ema(mdm, n)
    dx = []
    for i in range(len(c)):
        if tr[i] is None or sp[i] is None or sm[i] is None or tr[i] == 0:
            dx.append(None)
            continue
        pdi, mdi = 100 * sp[i] / tr[i], 100 * sm[i] / tr[i]
        dx.append(0.0 if pdi + mdi == 0 else 100 * abs(pdi - mdi) / (pdi + mdi))
    first = next((i for i, v in enumerate(dx) if v is not None), len(dx))
    tail = ema(dx[first:], n)
    return [None] * first + tail


def highest(xs, n):
    return [None if i < n else max(xs[i - n:i]) for i in range(len(xs))]  # excludes current bar


def lowest(xs, n):
    return [None if i < n else min(xs[i - n:i]) for i in range(len(xs))]
