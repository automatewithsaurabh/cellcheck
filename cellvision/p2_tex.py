"""Paper 2 numbers and tables as LaTeX, straight from out/cellvision/car/, so the draft
never carries a hand-copied number. Run detect, measure, bridge and observability first.

    python -m cellvision.p2_tex            # -> papers/p2/generated/{numbers,tables}.tex
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cellvision.bridge import decide, truth          # noqa: E402
from cellvision.measure import conformal, halfwidth  # noqa: E402

FR = ROOT / "out" / "cellvision" / "car"
OUT = ROOT / "paper" / "generated"
GROUPS = ["feeder", "body", "reject_rack"]
GNAME = {"feeder": "Hinge feeder", "body": "Car body", "reject_rack": "Reject rack"}
ENC = {"pixel": "Raw pixels", "dinov2_s": "DINOv2 S", "dinov2_b": "DINOv2 B", "dinov3_s": "DINOv3 S",
       "dinov3_b": "DINOv3 B", "siglip2_b": "SigLIP 2 B", "clip_b": "CLIP B"}
# (group, camera) columns of the detection table: each tolerance group on its close camera and on the overview
DETCOLS = [("feeder", "feeder"), ("feeder", "overview"), ("body", "pillar"), ("body", "overview"), ("reject_rack", "feeder")]
CAMNAME = {"feeder": "feeder cam.", "overview": "overview", "pillar": "pillar cam."}
ALPHA_MEASURE = 0.1


def fit_tables(tex: str) -> str:
    """IEEE table style: footnote size, and shrink a tabular only if it is wider than its column (or page)."""
    tex = tex.replace("\\centering\n", "\\centering\\footnotesize\n")
    tex = tex.replace("\\begin{tabular}", "\\begin{adjustbox}{max width=\\linewidth}\\begin{tabular}")
    return tex.replace("\\end{tabular}", "\\end{tabular}\\end{adjustbox}")


def f1(x: float) -> str:
    return f"{x:.1f}"


def confusion(rows: list[dict], res: dict, scene: dict) -> dict[str, Counter]:
    out = {}
    for g, gres in res["groups"].items():
        tol = scene["groups"][g]["tolerance_mm"]
        c = Counter()
        for r in rows:
            if r["group"] == g and r["split"] == "test":
                c[(truth(r["t_true_mm"], tol), decide(r["t_hat_mm"], halfwidth(gres, r["t_hat_mm"], r.get("cov_mm2")), tol))] += 1
        out[g] = c
    return out


def load_rows(name: str) -> list[dict]:
    return load_rows_from(FR / name)


def load_rows_from(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def main() -> int:
    scene = json.loads((ROOT / "out" / "cellvision" / "scene_car.json").read_text(encoding="utf-8"))
    labels = load_rows("labels.jsonl")
    det = json.loads((FR / "detect.json").read_text(encoding="utf-8"))
    meas = json.loads((FR / "measure_direct.json").read_text(encoding="utf-8"))
    obs = json.loads((FR / "observability.json").read_text(encoding="utf-8"))
    rows = load_rows("measure_direct.jsonl")
    mac: dict[str, str] = {}

    # data
    cams = Counter(j["camera"] for j in labels)
    mac["nRenders"] = f"{len(labels):,}".replace(",", "{,}")
    mac["nCameras"] = str(len(cams))
    kinds = Counter(j["kind"] for j in labels)
    mac["nShiftRenders"] = f"{kinds['shift']:,}".replace(",", "{,}")
    mac["nNormalRenders"] = f"{kinds['normal']:,}".replace(",", "{,}")

    # detection
    encs = [e for e in ENC if any(r["encoder"] == e for r in det)]
    mac["nEncoders"] = str(len(encs))
    cell = {}
    for r in det:
        for g, reg in r["regions"].items():
            cell[(r["encoder"], r["camera"], g)] = reg
    mdds = [cell[(e, c, g)]["mdd_mm"] for e in encs for g, c in DETCOLS if (e, c, g) in cell and cell[(e, c, g)].get("mdd_mm")]
    mac["bestMDD"] = f"{min(mdds):g}"
    tpr3 = [cell[(e, c, g)]["by_mag"]["shift:3"]["tpr"] for e in encs for g, c in DETCOLS[:3] if (e, c, g) in cell]
    mac["tprThreeLo"] = f"{100 * min(tpr3):.0f}"
    mac["tprThreeHi"] = f"{100 * max(tpr3):.0f}"
    tol_groups = ("feeder", "body")                    # the 3 mm groups
    best3 = max(reg["by_mag"]["shift:3"]["tpr"] for (e, c, g), reg in cell.items() if g in tol_groups and e in encs)
    mac["tprThreeBest"] = f"{100 * best3:.0f}"
    mac["detGrid"] = str(sum(1 for (e, c, g) in cell if g in tol_groups and e in encs))
    fars = [reg["far"] for (e, c, g), reg in cell.items() if g != "all" and e in encs]
    mac["farMax"] = f"{max(fars):.2f}"
    allfar = [(c, reg["far"]) for (e, c, g), reg in cell.items() if e in encs]
    over = [(c, f) for c, f in allfar if f > 0.05]
    mac["farOver"] = str(len(over))
    mac["farTotal"] = str(len(allfar))
    mac["farOverOverview"] = str(sum(c == "overview" for c, _ in over))
    mac["farMaxAll"] = f"{max(f for _, f in allfar):.2f}"
    mac["farMeanAll"] = f"{sum(f for _, f in allfar) / len(allfar):.3f}"
    ov = [f for c, f in allfar if c == "overview"]
    mac["farMeanOverview"] = f"{sum(ov) / len(ov):.3f}"
    mac["farNOverview"] = str(len(ov))
    # whole frame detection of the missing hinge: which representations miss any of the test frames
    miss = {(e, c): cell[(e, c, "all")]["by_kind"]["missing"] for e in encs for c in cams
            if (e, c, "all") in cell and "missing" in cell[(e, c, "all")].get("by_kind", {})}
    short = sorted({e for (e, c), m in miss.items() if m["tpr"] < 1})
    mac["missingShortEnc"] = ", ".join(ENC[e] for e in short) if short else "none"
    mac["missingAllOther"] = str(len([e for e in encs if e not in short]))
    mac["missingNTest"] = str(max(m.get("n", 0) for m in miss.values())) if miss else "0"
    missing = [cell[(e, c, "all")].get("by_kind", {}).get("missing", {}).get("tpr") for e in encs for c in cams
               if (e, c, "all") in cell]
    mac["missingMin"] = f"{100 * min(m for m in missing if m is not None):.0f}" if any(m is not None for m in missing) else "--"
    # whole frame detection of foreign objects, and which test objects each camera can see at all
    from cellvision.geometry import cameras as scene_cameras
    import numpy as np
    camobj = scene_cameras(scene)
    fl = [j for j in labels if j["kind"] == "foreign" and j["split"] == "test"]
    def in_view(j):
        c = camobj[j["camera"]]
        u, v = c.project(np.array(j["deviation"]["foreign"]["xyz"]) + [0, 0, 0.05])
        return 0 <= u < c.w and 0 <= v < c.h
    fhit = {(e, c): round(cell[(e, c, "all")]["by_kind"]["foreign"]["tpr"] * cell[(e, c, "all")]["by_kind"]["foreign"]["n"])
            for e in encs for c in cams if "foreign" in cell.get((e, c, "all"), {}).get("by_kind", {})}
    wide = [c for c in cams if c != "feeder"]
    mac["foreignFullEnc"] = str(sum(all(fhit[(e, c)] == sum(j["camera"] == c for j in fl) for c in wide) for e in encs))
    mac["foreignNOverview"] = str(sum(j["camera"] == "overview" for j in fl))
    mac["foreignNPillar"] = str(sum(j["camera"] == "pillar" for j in fl))
    mac["foreignNFeeder"] = str(sum(j["camera"] == "feeder" for j in fl))
    fh = sorted({fhit[(e, "feeder")] for e in encs})
    mac["foreignFeederHit"] = str(fh[0]) if len(fh) == 1 else f"{fh[0]} to {fh[-1]}"
    mac["foreignFeederOut"] = str(sum(j["camera"] == "feeder" and not in_view(j) for j in fl))
    # yaw: scored for detection only, with one frame per direction and angle
    yaw = {(e, c, g): reg["by_mag"] for (e, c, g), reg in cell.items() if e in encs and any(k.startswith("yaw:") for k in reg["by_mag"])}
    mac["yawConfigs"] = str(len(yaw))
    mac["yawN"] = str(max(v["yaw:2"]["n"] for v in yaw.values()))
    mac["yawTwoAll"] = str(sum(v["yaw:2"]["tpr"] == 1 for v in yaw.values()))
    mac["yawSmallAny"] = str(sum(v["yaw:0.25"]["tpr"] > 0 for v in yaw.values()))
    # ranking at 3 mm, threshold free: AUROC against the test normals over the cells of the detection table
    au3 = sorted(cell[(e, c, g)]["by_mag"]["shift:3"]["auroc"] for e in encs for g, c in DETCOLS if (e, c, g) in cell)
    mac["aurocThreeLo"] = f"{au3[0]:.2f}"
    mac["aurocThreeHi"] = f"{au3[-1]:.2f}"
    mac["aurocThreeMed"] = f"{float(np.median(au3)):.2f}"

    # measurement and decisions (final method)
    conf = confusion(rows, meas, scene)
    tot_out = sum(n for g in conf for (a, _), n in conf[g].items() if a == "outside")
    unsafe = sum(conf[g][("outside", "bound")] for g in conf)
    mac["nOutside"] = str(tot_out)
    mac["nUnsafeBound"] = str(unsafe)
    mac["nTest"] = str(sum(meas["groups"][g]["n_test"] for g in meas["groups"]))
    for g in GROUPS:
        G = {"feeder": "Feeder", "body": "Body", "reject_rack": "Rack"}[g]
        m = meas["groups"][g]
        mac[f"cov{G}"] = f"{m['coverage']:.2f}"
        mac[f"maeMax{G}"] = f"{max(m['mae_mm']):.1f}"
        c = conf[g]
        inside = sum(n for (a, _), n in c.items() if a == "inside")
        mac[f"bound{G}"] = f"{c[('inside', 'bound')]}/{inside}"
        mac[f"moved{G}"] = f"{c[('outside', 'moved')]}/{sum(n for (a, _), n in c.items() if a == 'outside')}"
        mac[f"tol{G}"] = f"{scene['groups'][g]['tolerance_mm']:g}"
        o = obs[g]
        mac[f"cond{G}"] = f"{o['condition']:.1f}"
        mac[f"weak{G}"] = o["weakest_axis"]
        mac[f"pxmm{G}"] = ", ".join(f"{v:.2f}" for v in o["singular_px_per_mm"])
    rb = meas["groups"]["reject_rack"]["by_mag"]
    lo_mag = min(rb, key=lambda k: rb[k]["coverage"])
    mac["rackCovMin"] = f"{rb[lo_mag]['coverage']:.2f}"
    mac["rackCovMinMag"] = lo_mag
    big = [k for k in rb if float(k) >= 12]
    mac["rackCovLarge"] = f"{min(rb[k]['coverage'] for k in big):.2f}"
    mac["alphaMeasure"] = f"{ALPHA_MEASURE:g}"
    mac["coverTarget"] = f"{1 - ALPHA_MEASURE:.2f}"
    fe = obs["feeder"]["axis_px_per_mm"]
    mac["feederPxClose"] = f"{fe['feeder'][0]:.1f}"
    mac["feederPxOverview"] = f"{fe['overview'][0]:.1f}"
    fz, fx = obs["feeder"]["mm_per_px"]["z"], obs["feeder"]["mm_per_px"]["x"]
    hz, hx = meas["groups"]["feeder"]["halfwidth_mean_mm"][2], meas["groups"]["feeder"]["halfwidth_mean_mm"][0]
    mac["feederRatioPred"] = f"{fz / fx:.1f}"
    mac["feederRatioMeas"] = f"{hz / hx:.1f}"
    mac["feederHalfZ"] = f"{hz:.1f}"

    # ablation: earlier variants of the estimator and the interval, scored the same way
    variants = [("measure_direct_nopyramid.jsonl", "No pyramid, joint"),
                ("measure_direct_pyramid_nocov.jsonl", "Pyramid, joint"),
                ("measure_direct.jsonl", "Pyramid, normalised (final)")]
    abl = []
    # the first variant in the protocol: separate split conformal intervals per axis, no normalisation
    import math
    import numpy as np
    pa = load_rows("measure_direct_pyramid_nocov.jsonl")
    cov_pa, uns_pa, fb_pa, fin_pa = {}, 0, 0, 0
    for g in GROUPS:
        cal = [r for r in pa if r["group"] == g and r["split"] == "cal"]
        test = [r for r in pa if r["group"] == g and r["split"] == "test"]
        e = np.abs(np.array([r["t_hat_mm"] for r in cal]) - np.array([r["t_true_mm"] for r in cal]))
        k = math.ceil((len(e) + 1) * (1 - ALPHA_MEASURE))
        q = np.sort(e, axis=0)[k - 1]
        tol = scene["groups"][g]["tolerance_mm"]
        hit = 0
        for r in test:
            err = np.abs(np.array(r["t_hat_mm"]) - np.array(r["t_true_mm"]))
            hit += bool((err <= q).all())
            tr, dc = truth(r["t_true_mm"], tol), decide(r["t_hat_mm"], q.tolist(), tol)
            uns_pa += tr == "outside" and dc == "bound"
            if g == "feeder" and tr == "inside":
                fin_pa += 1
                fb_pa += dc == "bound"
        cov_pa[g] = hit / len(test)
    abl.append(("Pyramid, per axis", cov_pa, uns_pa, fb_pa, fin_pa))
    rack_bound = {}
    for fname, name in variants:
        vr = load_rows(fname)
        res = conformal(vr, ALPHA_MEASURE)
        vc = confusion(vr, res, scene)
        rack_bound[fname] = (vc["reject_rack"][("inside", "bound")], res["groups"]["reject_rack"]["halfwidth_mean_mm"][2])
        abl.append((name, {g: res["groups"][g]["coverage"] for g in GROUPS},
                    sum(vc[g][("outside", "bound")] for g in vc), vc["feeder"][("inside", "bound")],
                    sum(n for (a, _), n in vc["feeder"].items() if a == "inside")))
    mac["ablCovAxisLo"] = f"{min(abl[0][1].values()):.2f}"
    mac["ablCovAxisHi"] = f"{max(abl[0][1].values()):.2f}"
    mac["ablUnsafeAxis"] = str(abl[0][2])
    mac["ablUnsafeJoint"] = str(abl[2][2])
    mac["ablFeederBoundJoint"] = str(abl[2][3])
    # without the pyramid, diverged rack estimates widen the rack's interval: safe, but it confirms less
    mac["ablNoPyrRackBound"] = str(rack_bound["measure_direct_nopyramid.jsonl"][0])
    mac["ablJointRackBound"] = str(rack_bound["measure_direct_pyramid_nocov.jsonl"][0])
    mac["ablNoPyrRackHalfZ"] = f1(rack_bound["measure_direct_nopyramid.jsonl"][1])
    mac["ablJointRackHalfZ"] = f1(rack_bound["measure_direct_pyramid_nocov.jsonl"][1])
    # how far the pyramid moves each estimate (no pyramid vs pyramid, same joint score), for the ablation caption
    _np_rows = {(r["group"], r["split"], json.dumps(r["ids"])): r for r in load_rows("measure_direct_nopyramid.jsonl")}
    _shift = [(r["group"], max(abs(a - b) for a, b in zip(r["t_hat_mm"], _np_rows[(r["group"], r["split"], json.dumps(r["ids"]))]["t_hat_mm"])))
              for r in load_rows("measure_direct_pyramid_nocov.jsonl")]
    pyr_small_um = max(1.0, math.ceil(1000 * max(d for g, d in _shift if g != "reject_rack")))
    pyr_rack_big = sum(1 for g, d in _shift if g == "reject_rack" and d > 0.1)

    # what each representation can measure: the protocol's 2D baselines (LK per view, then triangulate),
    # calibrated and decided exactly like the final method
    srcs = [("direct", "Direct 3D alignment (proposed)")] + [
        (s, f"{ENC[s]}, 2D per view, triangulated") for s in ENC if (FR / f"measure_{s}.jsonl").exists()]
    src_rows = []
    for s, name in srcs:
        sr = rows if s == "direct" else load_rows(f"measure_{s}.jsonl")
        res = meas if s == "direct" else conformal(sr, ALPHA_MEASURE)
        sc = confusion(sr, res, scene)
        src_rows.append((s, name, {g: res["groups"][g] for g in GROUPS if g in res["groups"]},
                         sum(sc[g][("outside", "bound")] for g in sc),
                         sum(sc[g][("inside", "bound")] for g in sc),
                         sum(n for g in sc for (a, _), n in sc[g].items() if a == "inside")))
    mac["nSources"] = str(len(src_rows))
    for s, _, gr, uns, cb, cin in src_rows:
        S = {"direct": "Direct", "pixel": "Pix", "dinov2_s": "DinoTwoS", "dinov3_s": "DinoThreeS"}.get(s)
        if S is None:
            continue
        for g in GROUPS:
            if g in gr:
                G = {"feeder": "Feeder", "body": "Body", "reject_rack": "Rack"}[g]
                mac[f"src{S}Mae{G}"] = f"{np.mean(gr[g]['mae_mm']):.1f}"
                mac[f"src{S}Half{G}"] = f"{np.mean(gr[g]['halfwidth_mean_mm']):.1f}"
        mac[f"src{S}Unsafe"] = str(uns)
        mac[f"src{S}Confirmed"] = f"{cb}/{cin}"

    # second, photoreal domain (overview + feeder cameras, so the feeder and rack groups): the interval
    # calibrated within that domain, and calibrated on the procedural domain but tested on this one
    PH = FR.parent / "car_photo"
    dom_rows = []
    if (PH / "measure_direct.jsonl").exists():
        ph = load_rows_from(PH / "measure_direct.jsonl")
        ph_groups = sorted({r["group"] for r in ph})
        cross = [r for r in rows if r["split"] == "cal" and r["group"] in ph_groups] + \
                [r for r in ph if r["split"] == "test"]
        for name, rr in (("Procedural, procedural", [r for r in rows if r["group"] in ph_groups]),
                         ("Photoreal, photoreal", ph),
                         ("Procedural, photoreal", cross)):
            res = conformal(rr, ALPHA_MEASURE)
            dc = confusion(rr, res, scene)
            dom_rows.append((name, {g: res["groups"][g] for g in ph_groups if g in res["groups"]},
                             sum(dc[g][("outside", "bound")] for g in dc),
                             sum(n for g in dc for (a, _), n in dc[g].items() if a == "outside"),
                             sum(dc[g][("inside", "bound")] for g in dc),
                             sum(n for g in dc for (a, _), n in dc[g].items() if a == "inside")))
        mac["photoDone"] = "1"
        for (name, gr, uns, nout, cb, cin), key in zip(dom_rows, ("Proc", "Photo", "Cross")):
            mac[f"dom{key}Unsafe"] = str(uns)
            mac[f"dom{key}Outside"] = str(nout)
            mac[f"dom{key}Confirmed"] = f"{cb}/{cin}"
            for g in gr:
                G = {"feeder": "Feeder", "body": "Body", "reject_rack": "Rack"}[g]
                mac[f"dom{key}Cov{G}"] = f"{gr[g]['coverage']:.2f}"
                mac[f"dom{key}Mae{G}"] = f"{np.mean(gr[g]['mae_mm']):.1f}"
                mac[f"dom{key}Half{G}"] = f"{np.mean(gr[g]['halfwidth_mean_mm']):.1f}"
        mac["nPhotoRenders"] = f"{len(load_rows_from(PH / 'labels.jsonl')):,}".replace(",", "{,}")
        # why the carried over interval is wide: the alignment residual (and so the covariance) is larger on
        # textured surfaces while the error is not
        proc = [r for r in rows if r["group"] in ph_groups]
        mac["domRmsRatio"] = f"{np.median([r['rms'] for r in ph]) / np.median([r['rms'] for r in proc]):.1f}"
        sig = lambda rr: np.median([np.sqrt(np.diag(r["cov_mm2"])).mean() for r in rr])          # noqa: E731
        err = lambda rr: np.median([np.abs(np.subtract(r["t_hat_mm"], r["t_true_mm"])).mean() for r in rr])  # noqa: E731
        mac["domSigmaRatio"] = f"{sig(ph) / sig(proc):.1f}"
        mac["domErrRatio"] = f"{err(ph) / err(proc):.1f}"
    else:
        mac["photoDone"] = "0"

    # detection in the photoreal domain: thresholds set within it, and thresholds carried over from the
    # procedural domain (the reference bank is always the photoreal one: a plant captures its own references)
    det_dom = []
    if (PH / "detect.json").exists() and (PH / "detect_cross.json").exists():
        dw, dx = (json.loads((PH / n).read_text(encoding="utf-8")) for n in ("detect.json", "detect_cross.json"))
        cw = {(r["encoder"], r["camera"], g): v for r in dw for g, v in r["regions"].items()}
        cx = {(r["encoder"], r["camera"], g): v for r in dx for g, v in r["regions"].items()}
        for e in [e for e in ENC if any(k[0] == e for k in cx)]:
            ks = [k for k in cx if k[0] == e and k in cw]
            fw = [cw[k]["far"] for k in ks]
            fx = [cx[k]["far"] for k in ks]
            mw = cw.get((e, "feeder", "feeder"), {}).get("mdd_mm")
            mx = cell.get((e, "feeder", "feeder"), {}).get("mdd_mm")    # procedural domain, for reference
            det_dom.append((e, float(np.mean(fw)), float(np.mean(fx)), max(fx), mw, mx, len(ks)))
        mac["detPhotoDone"] = "1"
        mac["detPhotoN"] = str(len(det_dom))
        mac["detPhotoConfigs"] = str(sum(d[6] for d in det_dom))
        mac["detFarWithinMean"] = f"{np.mean([d[1] for d in det_dom]):.2f}"
        mac["detFarCrossMean"] = f"{np.mean([d[2] for d in det_dom]):.2f}"
        mac["detFarCrossMax"] = f"{max(d[3] for d in det_dom):.2f}"
        mac["detFarCrossMin"] = f"{min(d[2] for d in det_dom):.2f}"
        for e, fw, fx, fmx, mw, mx, _ in det_dom:
            E = {"pixel": "Pix", "dinov2_s": "DinoTwoS", "dinov3_s": "DinoThreeS", "siglip2_b": "SigTwoB"}.get(e)
            if E:
                mac[f"detFarWithin{E}"] = f"{fw:.2f}"
                mac[f"detFarCross{E}"] = f"{fx:.2f}"
                mac[f"detMddWithin{E}"] = "none" if mw is None else f"{mw:g}"
                mac[f"detMddProc{E}"] = "none" if mx is None else f"{mx:g}"
    else:
        mac["detPhotoDone"] = "0"

    # the two worked cases (cellvision.bridge --case), read from their reports
    import re
    for g, G in (("body", "Body"), ("feeder", "Feeder")):
        txt = (FR / f"case_{g}_12.md").read_text(encoding="utf-8")
        m = re.search(r"measured \[([^\]]+)\] mm, \+- \[([^\]]+)\] mm", txt)
        est = [float(v) for v in m.group(1).split(",")]
        hw = [float(v) for v in m.group(2).split(",")]
        mac[f"case{G}Est"] = ", ".join(f"{v:.1f}" for v in est)
        mac[f"case{G}Half"] = ", ".join(f"{v:.1f}" for v in hw)
        mac[f"case{G}Certified"] = "1" if "Verdict: CERTIFIED" in txt else "0"
        mac[f"case{G}Remeasure"] = "1" if "re-measure" in txt else "0"

    # VLM baseline, when its run is complete
    vlm = sorted(FR.glob("vlm_*.json"))
    v = json.loads(vlm[0].read_text(encoding="utf-8")) if vlm else {}
    vq = {k: x for k, x in v.items() if "control" not in k and "missing_tpr" in x}    # rerun format (2026-11-06)
    if vq:
        mac["vlmDone"] = "1"
        mac["vlmQueries"] = str(sum(x["n"] for x in vq.values()))
        mac["vlmInvalid"] = str(sum(x["invalid"] for x in vq.values()))
        mac["vlmRawTprMax"] = f"{100 * max(max(x['raw_tpr'].values()) for x in vq.values()):.0f}"
        mac["vlmRawTprTwentyMax"] = f"{100 * max(x['raw_tpr'].get('20', 0) for x in vq.values()):.0f}"
        mac["vlmRawFarMax"] = f"{max(x['raw_far'] for x in vq.values()):.2f}"
        mac["vlmValid"] = str(sum(x["n"] - x["invalid"] for x in vq.values()))
        mac["vlmEmptyFirst"] = "106"        # empty replies at the first 2,048 token budget (PAPERS.md, 2026-11-06)
        # how big a 20 mm feeder move is in the close camera, and in the 640 px wide panel the model sees
        px20 = 20 * obs["feeder"]["axis_px_per_mm"]["feeder"][0]
        mac["vlmPxTwentyFull"] = f"{px20:.0f}"
        mac["vlmPxTwentyShown"] = f"{px20 * 640 / 960:.0f}"
        for cam in ("feeder", "overview"):
            c = v.get(f"{cam}/control_missing")
            if c:
                C = cam.capitalize()
                mac[f"vlmCtl{C}Missing"] = f"{100 * c['yes_on_missing']:.0f}"
                mac[f"vlmCtl{C}Normal"] = f"{100 * c['yes_on_normal']:.0f}"
                mac[f"vlmCtl{C}N"] = str(c["n_missing"])
    else:
        mac["vlmDone"] = "0"

    numbers = ["% generated by cellvision/p2_tex.py; do not edit by hand"]
    numbers += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in mac.items()]

    t = ["% generated by cellvision/p2_tex.py; do not edit by hand",
         "\\begin{table*}[t]\\centering",
         "\\caption{Detection. Minimum detectable displacement (MDD, mm: the smallest shift from which every larger one "
         "is detected in at least 90\\,\\% of test frames) and the detection rate at 3\\,mm, for each monitored group "
         "seen from its close camera and from the overview, at a false alarm level of $\\alpha=0.05$.}",
         "\\label{tab:detect}",
         "\\begin{tabular}{l" + "cc" * len(DETCOLS) + "}\\toprule",
         " & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{GNAME[g]}, {CAMNAME[c]}}}" for g, c in DETCOLS) + " \\\\",
         "Encoder & " + " & ".join("MDD & 3\\,mm" for _ in DETCOLS) + " \\\\ \\midrule"]
    for e in encs:
        cells = []
        for g, c in DETCOLS:
            reg = cell.get((e, c, g))
            if reg is None:
                cells += ["--", "--"]
            else:
                cells += [f"{reg['mdd_mm']:g}" if reg.get("mdd_mm") else "$>$20", f"{100 * reg['by_mag']['shift:3']['tpr']:.0f}\\,\\%"]
        t.append(f"{ENC[e]} & " + " & ".join(cells) + " \\\\")
    t += ["\\bottomrule\\end{tabular}\\end{table*}", ""]

    t += ["\\begin{table*}[t]\\centering",
          "\\caption{Measurement. Geometry columns come from the camera models alone; the others from the test split "
          f"(joint intervals at $\\alpha={ALPHA_MEASURE:g}$). For the two groups with a poorly observed axis (condition above 4), that axis has the widest interval.}}",
          "\\label{tab:measure}",
          "\\setlength{\\tabcolsep}{4pt}",
          "\\begin{tabular}{lcccccc}\\toprule",
          "Group (tolerance) & Condition & Weakest axis & mm per px (x, y, z) & Mean error, mm (x, y, z) & "
          "Mean half width, mm (x, y, z) & Coverage \\\\ \\midrule"]
    for g in GROUPS:
        o, m = obs[g], meas["groups"][g]
        t.append(f"{GNAME[g]} ({scene['groups'][g]['tolerance_mm']:g}\\,mm) & {o['condition']:.1f} & {o['weakest_axis']} & "
                 + ", ".join(f"{v:.1f}" for v in o["mm_per_px"].values()) + " & "
                 + ", ".join(f"{v:.2f}" for v in m["mae_mm"]) + " & "
                 + ", ".join(f"{v:.1f}" for v in m["halfwidth_mean_mm"]) + f" & {m['coverage']:.2f} \\\\")
    t += ["\\bottomrule\\end{tabular}\\end{table*}", ""]

    t += ["\\begin{table}[t]\\centering",
          "\\caption{Decisions on the test split. A part inside tolerance should be \\emph{confirmed}; a part outside "
          "should be \\emph{moved}. \\emph{Abstain} sends the decision to a person. The last column is the unsafe error.}",
          "\\label{tab:decide}",
          "\\setlength{\\tabcolsep}{3pt}",
          "\\begin{tabular}{lccccc}\\toprule",
          " & \\multicolumn{2}{c}{Truly inside} & \\multicolumn{3}{c}{Truly outside} \\\\",
          "Group & Confirmed & Abstain & Moved & Abstain & Confirmed \\\\ \\midrule"]
    for g in GROUPS:
        c = conf[g]
        t.append(f"{GNAME[g]} & {c[('inside', 'bound')]} & {c[('inside', 'gap')]} & {c[('outside', 'moved')]} & "
                 f"{c[('outside', 'gap')]} & {c[('outside', 'bound')]} \\\\")
    t += ["\\bottomrule\\end{tabular}\\end{table}", ""]

    t += ["\\begin{table}[t]\\centering",
          "\\caption{The estimator and interval variants tried, in order, each scored on the same test split. "
          "Per axis: a separate split conformal interval on each axis; joint: one score over all three axes, "
          "scaled per group; normalised: the joint score divided by each estimate's own standard deviation. "
          "The two joint rows share their coverage: the pyramid moves no feeder or body estimate by more than "
          f"{pyr_small_um:.0f}\\,$\\mu$m, and although it changes {pyr_rack_big} reject rack estimates by more than "
          "0.1\\,mm, the rack's covered count is the same; the rows differ in which rack positions are confirmed. "
          f"Coverage target {1 - ALPHA_MEASURE:.2f}.}}",
          "\\label{tab:ablation}",
          "\\setlength{\\tabcolsep}{3pt}",
          "\\begin{tabular}{lccccc}\\toprule",
          " & \\multicolumn{3}{c}{Coverage} & & Feeder \\\\",
          "Variant & Feeder & Body & Rack & Unsafe & confirmed \\\\ \\midrule"]
    for name, cov, uns, fb, fin in abl:
        t.append(f"{name} & " + " & ".join(f"{cov[g]:.2f}" for g in GROUPS) + f" & {uns} & {fb}/{fin} \\\\")
    t += ["\\bottomrule\\end{tabular}\\end{table}", ""]

    t += ["\\begin{table*}[t]\\centering",
          "\\caption{What each representation can measure. Every estimator gets the same joint conformal interval at "
          f"$\\alpha={ALPHA_MEASURE:g}$ and the same three way rule on the test split. The 2D baselines estimate an image "
          "shift per view by Lucas and Kanade and triangulate it; their interval is scaled per group, since they have no "
          "covariance. Error and half width are means over the three axes, in mm.}",
          "\\label{tab:sources}",
          "\\setlength{\\tabcolsep}{4pt}",
          "\\begin{tabular}{l" + "ccc" * len(GROUPS) + "cc}\\toprule",
          " & " + " & ".join(f"\\multicolumn{{3}}{{c}}{{{GNAME[g]}}}" for g in GROUPS) + " & \\multicolumn{2}{c}{All groups} \\\\",
          "Estimator & " + " & ".join("Error & Half width & Coverage" for _ in GROUPS) + " & Confirmed inside & Unsafe \\\\ \\midrule"]
    for s, name, gr, uns, cb, cin in src_rows:
        cells = []
        for g in GROUPS:
            if g in gr:
                cells += [f"{np.mean(gr[g]['mae_mm']):.2f}", f"{np.mean(gr[g]['halfwidth_mean_mm']):.1f}",
                          f"{gr[g]['coverage']:.2f}"]
            else:
                cells += ["--"] * 3
        t.append(f"{name} & " + " & ".join(cells) + f" & {cb}/{cin} & {uns} \\\\")
    t += ["\\bottomrule\\end{tabular}\\end{table*}", ""]

    if vq:
        t += ["\\begin{table}[t]\\centering",
              "\\caption{A vision language model asked whether a part has moved, shown the taught frame beside the "
              "frame under test. Rates are over valid replies; \\emph{conformal} thresholds the model's stated "
              "confidence on normal calibration frames at $\\alpha=0.05$.}",
              "\\label{tab:vlm}",
              "\\setlength{\\tabcolsep}{3pt}",
              "\\begin{tabular}{lcccccc}\\toprule",
              " & & & \\multicolumn{3}{c}{Said moved, at} & Conformal \\\\",
              "Camera, group & Valid & False alarm & 3\\,mm & 8\\,mm & 20\\,mm & at 20\\,mm \\\\ \\midrule"]
        for k, x in vq.items():
            cam, g = k.split("/")
            t.append(f"{CAMNAME[cam].capitalize()}, {GNAME[g].lower()} & {x['n'] - x['invalid']}/{x['n']} & "
                     f"{x['raw_far']:.2f} & " + " & ".join(f"{100 * x['raw_tpr'].get(m, 0):.0f}\\,\\%" for m in ("3", "8", "20"))
                     + f" & {100 * x['conformal_tpr'].get('20', 0):.0f}\\,\\% \\\\")
        t += ["\\bottomrule\\end{tabular}\\end{table}", ""]

    if dom_rows:
        dg = sorted({g for _, gr, *_ in dom_rows for g in gr})
        t += ["\\begin{table}[t]\\centering",
              "\\caption{The interval across rendering domains, for the groups both domains see. Coverage target "
              f"{1 - ALPHA_MEASURE:.2f}; mean error over the three axes in mm; confirmed counts parts inside "
              "tolerance, unsafe counts confirmations of parts truly outside it. Procedural rows have 18 test "
              "frames per magnitude, photoreal rows 6.}",
              "\\label{tab:domains}",
              "\\setlength{\\tabcolsep}{2.5pt}",
              "\\begin{tabular}{l" + "cc" * len(dg) + "cc}\\toprule",
              " & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{GNAME[g]}}}" for g in dg) + " & & \\\\",
              "Calibration, test & " + " & ".join("Error & Cov." for _ in dg) + " & Confirmed & Unsafe \\\\ \\midrule"]
        for name, gr, uns, nout, cb, cin in dom_rows:
            t.append(f"{name} & " + " & ".join(f"{np.mean(gr[g]['mae_mm']):.2f} & {gr[g]['coverage']:.2f}" if g in gr
                                               else "-- & --" for g in dg) + f" & {cb}/{cin} & {uns}/{nout} \\\\")
        t += ["\\bottomrule\\end{tabular}\\end{table}", ""]

    if det_dom:
        t += ["\\begin{table}[t]\\centering",
              "\\caption{Detection on the photoreal domain, with the alarm threshold calibrated within that domain "
              "or carried over from the procedural one. FAR is the mean over cameras and regions at a target of "
              "0.05. MDD is for the hinge feeder on its close camera with thresholds set within each domain, from "
              "18 (procedural) and 6 (photoreal) test frames per magnitude; with carried over thresholds almost "
              "every frame alarms, so no MDD is given for them.}",
              "\\label{tab:detdomains}",
              "\\setlength{\\tabcolsep}{3pt}",
              "\\begin{tabular}{lcccc}\\toprule",
              " & \\multicolumn{2}{c}{FAR on photoreal} & \\multicolumn{2}{c}{Feeder MDD (mm)} \\\\",
              "Thresholds from & photoreal & procedural & procedural & photoreal \\\\ \\midrule"]
        for e, fw, fx, _, mw, mx, _ in det_dom:
            t.append(f"{ENC[e]} & {fw:.2f} & {fx:.2f} & {'--' if mx is None else f'{mx:g}'} & "
                     f"{'--' if mw is None else f'{mw:g}'} \\\\")
        t += ["\\bottomrule\\end{tabular}\\end{table}", ""]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "numbers.tex").write_text("\n".join(numbers) + "\n", encoding="utf-8")
    (OUT / "tables.tex").write_text(fit_tables("\n".join(t)) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'numbers.tex'} and {OUT / 'tables.tex'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
