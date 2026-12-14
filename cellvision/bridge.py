"""From a measurement to the engine's terms: evidence, gap, or a certified edit.

For each monitored group, the measured translation t_hat with its conformal
half-widths q (cellvision.measure) is compared with the group's tolerance tau
(scene file; an ASSUMPTION, see cellvision.scene):

    bound   every axis |t_hat| + q <= tau     the frame is confirmed: evidence
    moved   some axis |t_hat| - q  > tau      provably outside: propose a correction
    gap     anything else                     cannot tell: the engine abstains

A `moved` group whose frame a RAPID robtarget carries becomes a candidate edit:
the robtarget shifted by t_hat, made in the integrator's own module, lifted and
compared with the running program by the change-impact certificate. The
certificate is what an engineer signs; nothing here loads anything.

Scored on the test split against the ground truth: the dangerous error is
`bound` on a part that is really outside tolerance.

    python -m cellvision.bridge out/cellvision/car --source direct
    python -m cellvision.bridge out/cellvision/car --source direct --case feeder 12
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# group -> the robtarget in A7_Hinge.mod that the group's frame carries
ROBTARGET = {"feeder": "pFeeder", "body": "pHingeFace"}


def decide(t_hat: list[float], q: list[float], tol: float) -> str:
    if all(abs(t) + qq <= tol for t, qq in zip(t_hat, q)):
        return "bound"
    if any(abs(t) - qq > tol for t, qq in zip(t_hat, q)):
        return "moved"
    return "gap"


def truth(t_true: list[float], tol: float) -> str:
    return "inside" if max(abs(v) for v in t_true) <= tol else "outside"


def score(frames: Path, source: str) -> dict:
    scene = json.loads((ROOT / "out" / "cellvision" / "scene_car.json").read_text(encoding="utf-8"))
    res = json.loads((frames / f"measure_{source}.json").read_text(encoding="utf-8"))
    rows = [json.loads(ln) for ln in (frames / f"measure_{source}.jsonl").read_text(encoding="utf-8").splitlines() if ln]
    out = {}
    for g, gres in res["groups"].items():
        tol = scene["groups"][g]["tolerance_mm"]
        from cellvision.measure import halfwidth
        conf = Counter()
        for r in rows:
            if r["group"] == g and r["split"] == "test":
                conf[(truth(r["t_true_mm"], tol), decide(r["t_hat_mm"], halfwidth(gres, r["t_hat_mm"], r.get("cov_mm2")), tol))] += 1
        out[g] = {"tolerance_mm": tol, "sigma_mm": gres["sigma_mm"], "q_bin": gres["q_bin"], "confusion": {f"{a}->{b}": n for (a, b), n in sorted(conf.items())},
                  "unsafe_bound": conf[("outside", "bound")],
                  "n_outside": sum(n for (a, _), n in conf.items() if a == "outside")}
    return out


FRAME_OF = {"feeder": "hinge_feeder", "body": "body_hinge_face"}


def measured_pack(group: str, t_hat_mm: list[float], q_mm: list[float], alpha: float, ids: list[str],
                  tol: float, out: Path) -> Path:
    """A copy of the car cell pack in which the group's frame sits where the camera
    measured it, grounded in a measurement record (docs/VIS-A7-<frame>.md). This is
    the candidate cell model; the plant's own pack is never touched."""
    import shutil

    import yaml

    src = ROOT / "cell_pack_car"
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(src, out)
    frame = FRAME_OF[group]
    doc_id = f"VIS-A7-{frame}"
    cell = yaml.safe_load((out / "cell.yaml").read_text(encoding="utf-8"))
    old = cell["frames"][frame]["xyz"]
    cell["frames"][frame]["xyz"] = [round(o + t / 1000, 5) for o, t in zip(old, t_hat_mm)]
    cell["frames"][frame]["grounding"] = [f"doc:{doc_id}"]
    (out / "cell.yaml").write_text(yaml.safe_dump(cell, sort_keys=False), encoding="utf-8")
    (out / "docs" / f"{doc_id}.md").write_text(
        f"# {doc_id} - camera measurement of `{frame}`\n\n"
        f"Measured translation of the {group} from its taught position: "
        f"{[round(v, 2) for v in t_hat_mm]} mm, each axis +- {q_mm} mm "
        f"(split-conformal, alpha {alpha}; frames {', '.join(ids)}).\n\n"
        f"Frame moved from {old} m to {cell['frames'][frame]['xyz']} m in this candidate cell model.\n"
        f"Tolerance used for the decision: {tol} mm (assumption, not from the plant record).\n",
        encoding="utf-8")
    return out


def case(frames: Path, source: str, group: str, mag: float) -> str:
    """One test frame with `group` moved `mag` mm along +x: decision, the running
    program judged under the measured cell model, a re-teach candidate, its certificate."""
    from semantics import rapid
    from semantics.certificate import certify, render
    from validation_service.app import cell_pack
    from validation_service.app.models import ValidateRequest
    from validation_service.app.pipeline import validate
    from benchmark.rcgen_tasks import fixed

    scene = json.loads((ROOT / "out" / "cellvision" / "scene_car.json").read_text(encoding="utf-8"))
    res = json.loads((frames / f"measure_{source}.json").read_text(encoding="utf-8"))
    rows = [json.loads(ln) for ln in (frames / f"measure_{source}.jsonl").read_text(encoding="utf-8").splitlines() if ln]
    row = next(r for r in rows if r["group"] == group and r["split"] == "test" and r["t_true_mm"] == [mag, 0.0, 0.0])
    from cellvision.measure import halfwidth
    tol = scene["groups"][group]["tolerance_mm"]
    q = [round(v, 2) for v in halfwidth(res["groups"][group], row["t_hat_mm"], row.get("cov_mm2"))]
    d = decide(row["t_hat_mm"], q, tol)
    lines = [f"# {group}: true move {row['t_true_mm']} mm", "",
             f"- measured {[round(v, 2) for v in row['t_hat_mm']]} mm, +- {q} mm (conformal, alpha {res['alpha']})",
             f"- tolerance {tol} mm (assumption) -> **{d}**", ""]
    if d != "moved" or group not in ROBTARGET:
        return "\n".join(lines + ["No edit proposed."])
    # correct only the axes the measurement resolves (interval excludes zero); an axis
    # it cannot resolve keeps its taught value rather than absorbing measurement noise
    corr = [t if abs(t) > h else 0.0 for t, h in zip(row["t_hat_mm"], q)]
    residual_ok = all(h <= tol for t, h in zip(row["t_hat_mm"], q) if t != 0.0)
    pack = measured_pack(group, corr, q, res["alpha"], row["ids"], tol,
                         ROOT / "out" / "cellvision" / "packs" / f"{group}_{mag:g}")
    cell = cell_pack.load(str(pack))
    base = fixed("car")
    name = ROBTARGET[group]
    m = re.search(rf"(CONST robtarget {name}:=\[\[)([-\d.]+),([-\d.]+),([-\d.]+)(\])", base)
    xyz = [float(m.group(i)) + corr[i - 2] for i in (2, 3, 4)]
    lines += [f"- correction applied on the resolved axes only: {[round(c, 2) for c in corr]} mm",
              "- residual uncertainty after the correction is " +
              ("within the tolerance on every axis: the re-teach can be certified as is" if residual_ok else
               f"wider than the {tol:g} mm tolerance ({q} mm): **correction proposed - re-measure after the move "
               "before the certificate is signed**"), ""]
    cand = base[: m.start()] + m.group(1) + ",".join(f"{v:.1f}" for v in xyz) + m.group(5) + base[m.end():]
    lb, lc = rapid.lift(base, cell), rapid.lift(cand, cell)
    rb = validate(ValidateRequest(ir=lb.ir, cell_pack_ref=str(pack), run_controller=False))
    cert = certify(lb.ir, lc.ir, str(pack))
    lines += ["## The running program, under the measured cell model", "",
              f"Validator: **{rb.verdict.value}**" + "".join(f"\n- {a.code.value}: {a.summary}" for a in rb.abstain_reasons),
              "", "## Candidate re-teach", "",
              f"`{name}` -> [{', '.join(f'{v:.1f}' for v in xyz)}] mm (was [{m.group(2)}, {m.group(3)}, {m.group(4)}]); "
              f"the frame it binds to is grounded in `VIS-A7-{FRAME_OF[group]}`", "",
              f"Lifter: {lc.coverage()['read_pct']}% of statements read, {len(lc.blocking)} blocking gap(s)", "",
              render(cert)]
    return "\n".join(lines)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--source", default="direct")
    ap.add_argument("--case", nargs=2, metavar=("GROUP", "MM"))
    args = ap.parse_args()
    if args.case:
        md = case(args.frames, args.source, args.case[0], float(args.case[1]))
        (args.frames / f"case_{args.case[0]}_{args.case[1]}.md").write_text(md, encoding="utf-8")
        print(md)
        return 0
    out = score(args.frames, args.source)
    (args.frames / f"bridge_{args.source}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
