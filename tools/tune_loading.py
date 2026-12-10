"""Tune the LoadingWord renderer against the Assault Fire English art (reference only, never committed).

  tune_loading.py search AF_GAME_DIR FONT_DIR OUTDIR     coordinate search over geometry/flare/bullet/halo
  tune_loading.py gradients AF_GAME_DIR FONT_DIR OUTDIR  per-map gradient fit (bounded) + averaged default
Reference art is decoded into OUTDIR/ref (a local scratch folder).  Results are JSON numbers only
(translations/v155/loading-style.json for the gradients).
"""
import copy
import glob
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_loading_names as B  # noqa: E402
import loading_feasibility as lf  # noqa: E402
import loading_screens as L  # noqa: E402
import ue3_texture as U  # noqa: E402

EVAL = [("Seashore_3", "Neighborhoods"), ("Factory_1", "Assmebly Center"), ("Maya_3", "The Altar"),
        ("Knife_1", "The Sewer"), ("Capital_12", "Old Town"), ("Tank_3", "Ammar Tower"), ("Ship_4", "Aircraft Carrier")]
# search space: key -> steps (numbers) ; tuple keys move x/y together
STEPS = {
    "title_size": [-2, -1, 1, 2], "title_xy": "xy", "title_kern": [-.5, .5], "outline": [-1, 1], "glow_sigma": [-.5, .5],
    "glow_alpha": [-.15, .15], "sub_size": [-1, 1], "sub_x": [-1, 1], "sub_y": "suby", "sub_kern": [-.3, .3],
    "sub_lead": [-1, 1], "sub_outline": [-1, 1], "sub_glow_sigma": [-.4, .4], "sub_glow_alpha": [-.15, .15],
    "bullet_size": [-1, 1], "bullet_xy": "xy",
}
START = {}


def _ref_dir(out, af_game):
    d = os.path.join(out, "ref")
    os.makedirs(d, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(af_game, "CookedPC/UI/Maps/HUD_Map_*.upk"))):
        m = os.path.basename(f)[8:-4]
        dst = os.path.join(d, m + ".png")
        if os.path.exists(dst):
            continue
        try:
            data, pkg = U.load(f)
            e = next(x for x in pkg.exports if x["name"] == "LoadingWord_" + m)
            w, h, rgba = U.decode(U.read_texture(data, pkg, e))
            open(dst, "wb").write(U.png_bytes(w, h, rgba))
        except Exception:
            pass
    return d


def _one(job):
    m, title, params, ref, tmp = job
    out = os.path.join(tmp, "o_%s_%d.png" % (m, os.getpid()))
    L.render(title, B.MODES[B.AF[m][1]], out, params)
    return lf.score(os.path.join(ref, m + ".png"), out)


def evaluate(pool, params, ref, tmp, per_map=None):
    jobs = [(m, t, (per_map or {}).get(m, params), ref, tmp) for m, t in EVAL]
    return pool.map(_one, jobs)


CROP = "340x22+0+43"      # flare region: the line across and the star on it
FLARE_STEPS = {"core_sx": 1.5, "core_sy": 1.5, "streak_sx": 6, "streak_sy": 0.5, "halo_sx": 4, "halo_sy": 3, "halo_a": 0.15,
               "streak_a": 0.15, "core_w": 0.2, "streak_w": 0.2, "line_alpha": 0.08, "line_fade0": 30, "line_len": 30}


def _crop_raw(png):
    import subprocess
    return subprocess.run(["convert", png, "-background", "#46586a", "-flatten", "-crop", CROP, "+repage", "-depth", "8", "rgb:-"],
                          capture_output=True, check=True).stdout


def _flare_job(job):
    m, title, params, ref, tmp = job
    out = os.path.join(tmp, "o_%s_%d.png" % (m, os.getpid()))
    L.render(title, B.MODES[B.AF[m][1]], out, params)
    a, b = _crop_raw(os.path.join(ref, m + ".png")), _crop_raw(out)
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def flare_err(pool, params, ref, tmp):
    return sum(pool.map(_flare_job, [(m, t, params, ref, tmp) for m, t in EVAL])) / len(EVAL)


def search_flare(pool, ref, tmp, rounds=3):
    """Tune ONLY the flare parameters against the crop around the flare (global SSIM is not used)."""
    p = copy.deepcopy(L.PARAMS)
    best = flare_err(pool, p, ref, tmp)
    print("flare start", round(best, 3), flush=True)
    for _ in range(rounds):
        for k, st in FLARE_STEPS.items():
            for d in (-st, st):
                q = dict(p)
                q[k] = round(max(0.05, p[k] + d), 3)
                e = flare_err(pool, q, ref, tmp)
                if e < best:
                    best, p = e, q
                    print(k, q[k], round(best, 3), flush=True)
        for d in ((0, -1), (0, 1), (1, 0), (-1, 0), (0, .5), (0, -.5)):
            q = dict(p)
            q["flare_xy"] = (p["flare_xy"][0] + d[0], p["flare_xy"][1] + d[1])
            e = flare_err(pool, q, ref, tmp)
            if e < best:
                best, p = e, q
                print("flare_xy", q["flare_xy"], round(best, 3), flush=True)
    return p, best


def mean(rs, k="ssim"):
    return sum(r[k] for r in rs) / len(rs)


def search(pool, ref, tmp, rounds=2):
    p = copy.deepcopy(L.PARAMS)
    for k, v in START.items():
        p.setdefault(k, v)
    best = mean(evaluate(pool, p, ref, tmp))
    print("start", round(best, 4), flush=True)
    for _ in range(rounds):
        for k, st in STEPS.items():
            cands = []
            if st == "xy":
                cands = [(dx, dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (0, 2), (0, -2), (2, 0), (-2, 0))]
            elif st == "suby":
                cands = [(0, d) for d in (-2, -1, 1, 2)]
            for d in (cands or st):
                q = copy.deepcopy(p)
                if st == "xy":
                    q[k] = (p[k][0] + d[0], p[k][1] + d[1])
                elif st == "suby":
                    q["sub_y"] = (p["sub_y"][0] + d[1], 0)
                else:
                    q[k] = round(p[k] + d, 3)
                s = mean(evaluate(pool, q, ref, tmp))
                if s > best:
                    best, p = s, q
                    print(k, q.get(k), round(best, 4), flush=True)
    return p, best


def _rows(png, y0, y1, x0, x1, amin, lmin):
    import subprocess
    raw = subprocess.run(["convert", png, "-depth", "8", "rgba:-"], capture_output=True, check=True).stdout
    rows = []
    for y in range(y0, y1):
        acc, n = [0, 0, 0], 0
        for x in range(x0, x1):
            r, g, b, a = raw[(y * lf.W + x) * 4:(y * lf.W + x) * 4 + 4]
            if a >= amin and 0.299 * r + 0.587 * g + 0.114 * b >= lmin:
                acc[0] += r; acc[1] += g; acc[2] += b; n += 1
        rows.append(tuple(c / n for c in acc) if n >= 4 else None)
    return rows


def _stops(rows, n):
    pts = [(i, r) for i, r in enumerate(rows) if r]
    if len(pts) < 4:
        return None
    out = []
    for k in range(n):
        t = pts[0][0] + (pts[-1][0] - pts[0][0]) * k / (n - 1)
        lo = max((p for p in pts if p[0] <= t), key=lambda p: p[0])
        hi = min((p for p in pts if p[0] >= t), key=lambda p: p[0])
        f = 0 if hi[0] == lo[0] else (t - lo[0]) / (hi[0] - lo[0])
        out.append(tuple(lo[1][c] + (hi[1][c] - lo[1][c]) * f for c in range(3)))
    return out


def _hex(c):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)


def _unhex(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def fit_gradient(png, params, bound=30):
    """Title and subtitle gradient stops sampled from the reference fill pixels, clamped to +-bound of the default."""
    ty = params["title_xy"][1]
    t_rows = _rows(png, ty + 9, ty + 42, 10, 470, 250, 70)
    sy = params["sub_y"][0]
    s_rows = _rows(png, sy + 4, sy + 24, params["sub_x"], 500, 200, 80)
    res = {}
    for key, rows, name in (("title", t_rows, "fill_stops"), ("sub", s_rows, "sub_stops")):
        d = params[name]
        st = _stops(rows, len(d))
        if st is None:
            continue
        res[key] = [_hex(tuple(min(255, max(0, min(max(st[i][c], _unhex(d[i])[c] - bound), _unhex(d[i])[c] + bound)))
                               for c in range(3))) for i in range(len(d))]
    return res


def gradients(pool, ref, tmp, params, outjson):
    fits = {}
    for m in sorted(B.AF):
        png = os.path.join(ref, m + ".png")
        if os.path.exists(png):
            f = fit_gradient(png, params)
            if f:
                fits[m] = f
    avg = {}
    for key, name in (("title", "fill_stops"), ("sub", "sub_stops")):
        sets = [f[key] for f in fits.values() if key in f]
        avg[key] = [_hex(tuple(sum(_unhex(s[i])[c] for s in sets) / len(sets) for c in range(3))) for i in range(len(params[name]))]
    base = evaluate(pool, params, ref, tmp)
    d_params = dict(params, fill_stops=avg["title"], sub_stops=avg["sub"])
    avg_res = evaluate(pool, d_params, ref, tmp)
    per = {m: dict(params, fill_stops=fits[m].get("title", params["fill_stops"]), sub_stops=fits[m].get("sub", params["sub_stops"]))
           for m, _ in EVAL if m in fits}
    pm_res = evaluate(pool, params, ref, tmp, per)
    json.dump({"schema": 1, "default": {"fill_stops": avg["title"], "sub_stops": avg["sub"]}, "per_map": fits},
              open(outjson, "w"), indent=1, sort_keys=True)
    return base, avg_res, pm_res


if __name__ == "__main__":
    cmd, af, fonts, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    L.set_font_dir(fonts)
    ref = _ref_dir(out, af)
    with mp.Pool(min(7, os.cpu_count() or 1), initializer=L.set_font_dir, initargs=(fonts,)) as pool:
        if cmd == "flare":
            p, best = search_flare(pool, ref, out)
            keys = list(FLARE_STEPS) + ["flare_xy"]
            json.dump({k: p[k] for k in keys}, open(os.path.join(out, "flare.json"), "w"), indent=1)
            print("best", best)
        elif cmd == "search":
            p, best = search(pool, ref, out)
            json.dump(p, open(os.path.join(out, "params.json"), "w"), indent=1)
            print("best", best)
        else:
            p = json.load(open(os.path.join(out, "params.json")))
            for k in ("title_xy", "sub_y", "flare_xy", "bullet_xy"):
                p[k] = tuple(p[k])
            res = gradients(pool, ref, out, p, os.path.join(out, "loading-style.json"))
            for tag, rs in zip(("tuned-default-gradient", "avg-gradient", "per-map-gradient"), res):
                print(tag, round(mean(rs), 4), [round(r["ssim"], 3) for r in rs])
