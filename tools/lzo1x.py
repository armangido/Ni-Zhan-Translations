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
