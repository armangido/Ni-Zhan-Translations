"""Minimal pure-Python LZO1X decompressor (no dependencies), for UE3 bulk data."""


class LzoError(ValueError):
    pass


def decompress(src, out_len=None):
    src = bytes(src)
    n = len(src)
    out = bytearray()
    ip = 0

    def need(k):
        if ip + k > n:
            raise LzoError("input overrun")

    def copy_match(dist, length):
        if dist <= 0 or dist > len(out):
            raise LzoError("bad match distance")
        start = len(out) - dist
        if dist >= length:
            out.extend(out[start:start + length])
        else:
            for i in range(length):
                out.append(out[start + i])

    state = 0
    need(1)
    if src[0] > 17:
        t = src[0] - 17
        ip = 1
        need(t)
        out += src[ip:ip + t]
        ip += t
        state = 4 if t >= 4 else t
        if t < 4:
            state = t
        first_literal_big = True
    else:
        first_literal_big = False
    while True:
        need(1)
        t = src[ip]
        ip += 1
        if t < 16:
            if state == 0:
                if t == 0:
                    while True:
                        need(1)
                        b = src[ip]
                        ip += 1
                        if b:
                            t += 15 + b
                            break
                        t += 255
                t += 3
                need(t)
                out += src[ip:ip + t]
                ip += t
                state = 4
                first_literal_big = False
                continue
            elif state == 4 or first_literal_big and state == 4:
                need(1)
                m = src[ip]
                ip += 1
                dist = (m << 2) + (t >> 2) + 2049
                copy_match(dist, 3)
                s = t & 3
            else:
                need(1)
                m = src[ip]
                ip += 1
                dist = (m << 2) + (t >> 2) + 1
                copy_match(dist, 2)
                s = t & 3
        elif t >= 64:
            need(1)
            m = src[ip]
            ip += 1
            dist = (m << 3) + ((t >> 2) & 7) + 1
            copy_match(dist, (t >> 5) + 1)
            s = t & 3
        elif t >= 32:
            ln = t & 31
            if ln == 0:
                while True:
                    need(1)
                    b = src[ip]
                    ip += 1
                    if b:
                        ln += 31 + b
                        break
                    ln += 255
            need(2)
            v = src[ip] | (src[ip + 1] << 8)
            ip += 2
            copy_match((v >> 2) + 1, ln + 2)
            s = v & 3
        else:
            ln = t & 7
            if ln == 0:
                while True:
                    need(1)
                    b = src[ip]
                    ip += 1
                    if b:
                        ln += 7 + b
                        break
                    ln += 255
            need(2)
            v = src[ip] | (src[ip + 1] << 8)
            ip += 2
            dist = 16384 + ((t & 8) << 11) + (v >> 2)
            if dist == 16384:
                if out_len is not None and len(out) != out_len:
                    raise LzoError("length mismatch %d != %d" % (len(out), out_len))
                return bytes(out)
            copy_match(dist, ln + 2)
            s = v & 3
        if s:
            need(s)
            out += src[ip:ip + s]
            ip += s
        state = s
        first_literal_big = False


def _ext(n):
    """Length extension bytes: runs of 0 then the remainder (n is already reduced)."""
    out = bytearray()
    while n > 255:
        out.append(0)
        n -= 255
    out.append(n)
    return out


def compress(src):
    """Simple greedy LZO1X compressor (M2/M3 matches, 16 KiB window); output is accepted by any
    LZO1X decoder, not size-optimal like lzo1x-999."""
    src = bytes(src)
    n = len(src)
    out = bytearray()
    table = {}
    ip = lit0 = 0           # lit0 = start of pending literals
    last_match_at = -1      # index in `out` of the last match's trailing 2-bit slot byte

    def flush_literals(end, final=False):
        nonlocal last_match_at
        t = end - lit0
        if t == 0:
            return
        if last_match_at >= 0 and t <= 3:
            out[last_match_at] |= t
        elif last_match_at < 0 and not out:
            if t <= 238:
                out.append(17 + t)
            else:
                out.append(0)
                out.extend(_ext(t - 18))
        elif t <= 18:
            out.append(t - 3)
        else:
            out.append(0)
            out.extend(_ext(t - 18))
        out.extend(src[lit0:end])

    while ip + 4 <= n:
        key = src[ip:ip + 3]       # 3-byte hash chain, best of the last 48 candidates (longest, then nearest)
        chain = table.setdefault(key, [])
        best_ln, cand = 0, None
        for c in reversed(chain[-48:]):
            if ip - c > 0x4000:
                break
            m = 0
            while ip + m < n and src[c + m] == src[ip + m] and m < 1 << 16:
                m += 1
            if m > best_ln:
                best_ln, cand = m, c
        chain.append(ip)
        if cand is None or best_ln < 4 or (best_ln == 4 and ip - cand > 0x800):
            ip += 1
            continue
        ln = best_ln
        off = ip - cand
        flush_literals(ip)
        if ln <= 8 and off <= 0x800:
            out.append(((ln - 1) << 5) | (((off - 1) & 7) << 2))
            out.append((off - 1) >> 3)
            last_match_at = len(out) - 2
        else:
            if ln - 2 <= 31:
                out.append(32 | (ln - 2))
            else:
                out.append(32)
                out.extend(_ext(ln - 33))
            out.append(((off - 1) << 2) & 0xFF)
            out.append((off - 1) >> 6)
            last_match_at = len(out) - 2
        ip += ln
        lit0 = ip
    # trailing literals; a first literal run with no match yet is the stream start
    t = n - lit0
    if t:
        if last_match_at >= 0 and t <= 3:
            out[last_match_at] |= t
            out.extend(src[lit0:n])
        else:
            flush_literals(n)
    out.extend(b"\x11\x00\x00")
    return bytes(out)
