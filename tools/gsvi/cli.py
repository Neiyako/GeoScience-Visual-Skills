"""Unified command line interface for GSVI."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if hasattr(value, "tolist"):
        try:
            return value.tolist()
        except Exception:
            return str(value)
    return value


def _dump_json(value: Any, path: str | Path | None = None) -> None:
    text = json.dumps(_jsonable(value), indent=2, ensure_ascii=False, default=str) + "\n"
    if path and str(path) != "-":
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target}")
    else:
        print(text, end="")


def _table(rows: Sequence[Sequence[Any]], headers: Sequence[str]) -> str:
    cells = [[str(c) for c in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in cells:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    lines = ["  ".join(h.ljust(widths[i]) for i, h in enumerate(headers)),
             "  ".join("-" * widths[i] for i in range(len(headers)))]
    for row in cells:
        lines.append("  ".join(str(c).ljust(widths[i]) for i, c in enumerate(row)))
    return "\n".join(lines)


# --------------------------------------------------------------------------- commands


def cmd_env(args) -> int:
    from .environment import check_environment

    report = check_environment(deep=args.deep)
    if args.json:
        _dump_json(report)
        return 0
    print(f"GSVI environment: {report['status']}")
    print(f"Python {report['python']} at {report['executable']}")
    print(f"Platform: {report['platform']}")
    print("Core packages: " + ", ".join(
        f"{k} {v}" if v else f"{k} MISSING" for k, v in report["packages"]["core"].items()))
    print("Fonts: " + ", ".join(f"{k}={'yes' if v else 'no'}" for k, v in report["fonts"].items()))
    print(f"Engines available: {', '.join(report['engines_available']) or 'none'}")
    for warning in report["warnings"]:
        print(f"WARNING: {warning}")
    return 0 if report["status"] != "FAIL" else 1


def cmd_palette_analyze(args) -> int:
    from .palettes import analyze, list_palettes

    if args.id:
        ids = list(args.id)
    elif args.kind:
        ids = [p.id for p in list_palettes(kind=args.kind)]
    else:
        ids = [p.id for p in list_palettes()]
    results = [analyze(pid) for pid in ids]
    if args.json:
        _dump_json(results)
        return 0
    rows = []
    for result in results:
        issues = ", ".join(i["code"] for i in result["issues"]) or "-"
        rows.append([result["id"], result["kind"], result["verdict"], issues])
    print(_table(rows, ["id", "kind", "verdict", "issues"]))
    return 0


def cmd_palette_preview(args) -> int:
    from .preview import render_catalog_overview, render_palette_preview

    out = Path(args.out)
    if args.id:
        target = out if out.suffix.lower() == ".png" else out / "palette-preview-selected.png"
        analyses = render_palette_preview(target, palettes=list(args.id), preset=args.preset)
        print(f"wrote {target}")
        for result in analyses:
            print(f"  {result['id']}: {result['verdict']}")
        return 0
    if args.kind:
        target = out if out.suffix.lower() == ".png" else out / f"palette-preview-{args.kind}.png"
        analyses = render_palette_preview(target, kind=args.kind, preset=args.preset)
        print(f"wrote {target}")
        for result in analyses:
            print(f"  {result['id']}: {result['verdict']}")
        return 0
    if out.suffix.lower() == ".png":
        analyses = render_palette_preview(out, preset=args.preset)
        print(f"wrote {out}")
        for result in analyses:
            print(f"  {result['id']}: {result['verdict']}")
        return 0
    paths = render_catalog_overview(out, preset=args.preset)
    for kind, path in paths.items():
        print(f"wrote {path}")
    return 0


def cmd_font_check(args) -> int:
    from .fonts import render_font_preview, theme_font_report
    from .presets import list_presets

    if args.all_presets:
        reports = [theme_font_report(p) for p in list_presets()]
        if args.json:
            _dump_json(reports)
        else:
            rows = [[r["preset"], r["resolved_latin"] or "MISSING", r["resolved_cjk"] or "MISSING",
                     "ok" if r["cjk_glyph_coverage"].get("ok") else "incomplete"] for r in reports]
            print(_table(rows, ["preset", "latin", "cjk", "cjk glyphs"]))
        return 0
    report = theme_font_report(args.preset)
    if args.preview:
        path = render_font_preview(args.preview, preset=args.preset)
        report["preview"] = str(path)
    if args.json:
        _dump_json(report)
    else:
        print(f"Preset: {report['preset']}")
        print(f"Latin resolved: {report['resolved_latin']} (missing: {', '.join(report['missing_latin']) or 'none'})")
        print(f"CJK resolved:   {report['resolved_cjk']} (missing: {', '.join(report['missing_cjk']) or 'none'})")
        print(f"CJK glyph coverage: {'OK' if report['cjk_glyph_coverage'].get('ok') else 'INCOMPLETE'}")
        if args.preview:
            print(f"preview: {report['preview']}")
    return 0


def cmd_preset(args) -> int:
    from .presets import (load_preset, matplotlib_rc, to_css, to_ggplot_theme,
                          to_plotly_template, to_tokens)

    preset = load_preset(args.name)
    if args.format == "rc":
        rc = matplotlib_rc(preset)
        out = {}
        for key, value in rc.items():
            if key == "axes.prop_cycle":
                out[key] = [entry.get("color") for entry in value]
            else:
                out[key] = value
        _dump_json(out, args.out)
    elif args.format == "plotly":
        _dump_json(to_plotly_template(preset), args.out)
    elif args.format == "ggplot":
        text = to_ggplot_theme(preset)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"wrote {args.out}")
        else:
            print(text, end="")
    elif args.format == "css":
        text = to_css(preset)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"wrote {args.out}")
        else:
            print(text, end="")
    elif args.format == "tokens":
        _dump_json(to_tokens(preset), args.out)
    return 0


def cmd_engines(args) -> int:
    from .engines import matrix_markdown, query

    if args.matrix:
        text = matrix_markdown(deep=args.deep)
        if args.out:
            Path(args.out).write_text(text + "\n", encoding="utf-8")
            print(f"wrote {args.out}")
        else:
            print(text)
        return 0
    rows = query(
        capability=args.capability,
        language=args.language,
        category=args.category,
        gradient=args.gradient,
        three_d=args.three_d,
        available_only=args.available,
        deep=args.deep,
    )
    if args.json:
        _dump_json(rows)
        return 0
    table = [[r["id"], r["language"], r["category"], r["status"],
              ",".join(r["capabilities"][:4])] for r in rows]
    print(_table(table, ["id", "language", "category", "status", "capabilities"]))
    return 0


def _expand_paths(paths: Sequence[str]) -> list[Path]:
    out = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            out.extend(sorted(p for p in path.rglob("*") if p.suffix.lower() in
                              (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".pdf", ".svg")))
        else:
            out.append(path)
    return out


def cmd_qa(args) -> int:
    from .qa import aggregate, inspect_image, inspect_pdf, to_markdown, write_report

    checks = []
    for path in _expand_paths(args.paths):
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            checks.extend(inspect_pdf(path))
        elif suffix in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".gif"):
            checks.extend(inspect_image(path, expected_dpi=args.dpi))
        else:
            checks.append(__import__("gsvi.qa", fromlist=["Check"]).Check(
                "output.unsupported", "output", "not_run",
                f"no inspector for {suffix or 'unknown'}", {"path": str(path)}))
    report = aggregate(checks, {"paths": [str(p) for p in _expand_paths(args.paths)]})
    print(f"Verdict: {report['verdict']}  {report['counts']}")
    for row in report["checks"]:
        if row["status"] in ("warn", "fail", "not_run"):
            print(f"  {row['status']:7s} {row['id']}: {row['message']}")
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    if args.json_out:
        write_report(report, args.json_out)
        print(f"wrote {args.json_out}")
    if args.markdown_out:
        Path(args.markdown_out).write_text(to_markdown(report), encoding="utf-8")
        print(f"wrote {args.markdown_out}")
    return 0 if report["verdict"] in ("PASS", "CONDITIONAL_PASS") else 1


def cmd_regression(args) -> int:
    from .regression import capture_baseline, compare_dirs, compare_images

    if args.reg_command == "capture":
        result = capture_baseline(args.source, args.baseline, overwrite=args.overwrite,
                                  exclude=tuple(args.exclude))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.reg_command == "compare":
        result = compare_images(args.a, args.b)
        if args.json_out:
            _dump_json(result, args.json_out)
        else:
            print(f"{result['verdict']}: ssim={result.get('ssim')} dhash={result.get('dhash_distance')}")
        return 0 if result["verdict"] != "FAIL" else 1
    result = compare_dirs(args.baseline, args.current, exclude=tuple(args.exclude))
    if args.json_out:
        _dump_json(result, args.json_out)
    else:
        print(f"Verdict: {result['verdict']} ({result.get('count', 0)} images)")
        for row in result.get("comparisons", []):
            if row.get("verdict") != "PASS":
                print(f"  {row.get('verdict')} {row.get('relative', row.get('baseline'))} "
                      f"ssim={row.get('ssim')} dhash={row.get('dhash_distance')}")
        if result.get("missing"):
            print("missing: " + ", ".join(result["missing"]))
        if result.get("extra_current_images"):
            print("extra: " + ", ".join(result["extra_current_images"]))
    return 0 if result["verdict"] in ("PASS", "CONDITIONAL_PASS") else 1


def cmd_install_skills(args) -> int:
    from .paths import SKILLS_DIR

    target = Path(args.target).expanduser().resolve()
    if target == SKILLS_DIR.resolve():
        print("target is the source skills directory; choose another destination", file=sys.stderr)
        return 2
    target.mkdir(parents=True, exist_ok=True)
    installed, skipped = [], []
    for skill in sorted(SKILLS_DIR.iterdir()):
        if not (skill / "SKILL.md").exists():
            continue
        dest = target / skill.name
        if dest.exists() or dest.is_symlink():
            if not args.force:
                skipped.append(skill.name)
                continue
            if dest.is_symlink() or dest.is_file():
                dest.unlink()
            elif dest.is_dir() and (dest / "SKILL.md").exists():
                shutil.rmtree(dest)
            else:
                print(f"refusing to replace unrelated directory: {dest}", file=sys.stderr)
                skipped.append(skill.name)
                continue
        if args.copy:
            shutil.copytree(skill, dest)
        else:
            dest.symlink_to(skill.resolve(), target_is_directory=True)
        installed.append(skill.name)
    print(f"installed: {', '.join(installed) or 'none'}")
    if skipped:
        print(f"skipped (exists, use --force): {', '.join(skipped)}")
    print(f"target: {target}")
    return 0


def cmd_plan(args) -> int:
    from .plan import DataProfile, plan_figure, write_plan

    profile = DataProfile(
        kind=args.data_kind,
        rows=args.rows,
        has_space=args.spatial,
        has_crs=args.crs,
        has_time=args.time,
        units={},
    )
    plan = plan_figure(
        args.question,
        data_profile=profile,
        visual_system=args.visual_system,
        preset=args.preset,
        journal=args.journal,
        n_panels=args.panels,
        requested_3d=args.three_d,
        formats=tuple(args.formats or ("png", "pdf")),
        width_mm=args.width,
        dpi=args.dpi,
    )
    if args.json_out:
        path = write_plan(plan, args.json_out)
        print(f"wrote {path}")
    elif args.json:
        _dump_json(plan.to_dict())
    else:
        data = plan.to_dict()
        print(f"Chart:  {data['chart_type']}")
        print(f"System: {data['visual_system']}  Preset: {data['typography']['preset']}")
        print(f"Engine: {data['engine']}  Dimensions: {data['dimensions']}")
        print(f"Output: {', '.join(data['output']['formats'])} at "
              f"{data['output']['width_mm']} mm, {data['output']['dpi']} dpi")
        if data["questions"]:
            print("Questions:")
            for question in data["questions"]:
                print(f"  - {question}")
        if data["assumptions"]:
            print("Assumptions:")
            for assumption in data["assumptions"]:
                print(f"  - {assumption}")
    return 0


def cmd_systems(args) -> int:
    from .systems import list_systems, validate_systems

    rows = list_systems()
    issues = validate_systems()
    if args.json:
        _dump_json({"systems": rows, "issues": issues})
        return 0 if not [i for i in issues if i["severity"] == "fail"] else 1
    table = [[row["id"], row["name"], row["default_preset"],
              ", ".join(row["presets"]), ", ".join(row["use_for"][:2])]
             for row in rows]
    print(_table(table, ["id", "name", "default", "presets", "use for"]))
    failures = [issue for issue in issues if issue["severity"] == "fail"]
    for issue in failures:
        print(f"FAIL {issue['system']}.{issue['field']}: {issue['message']}")
    return 0 if not failures else 1


def cmd_sources(args) -> int:
    from .datasources import get_source, health_check, list_sources, validate_registry

    if args.id:
        try:
            source = get_source(args.id)
        except KeyError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        if args.json:
            _dump_json(source)
        else:
            for key, value in source.items():
                print(f"{key}: {value}")
        return 0
    if args.health:
        rows = health_check()
        if args.json:
            _dump_json(rows)
            return 0
        table = [[row["id"], row["local_status"], row["url_status"],
                  str(row["license_verified"])] for row in rows]
        print(_table(table, ["id", "local cache", "url", "license verified"]))
        print("URL status is NOT_RUN: no network probe was performed.")
        return 0
    sources = list_sources()
    issues = validate_registry()
    if args.json:
        _dump_json({"sources": sources, "issues": issues})
    else:
        table = [[source["id"], source["data_type"], source["publisher"],
                  source["verification"]] for source in sources]
        print(_table(table, ["id", "type", "publisher", "verification"]))
        failures = [issue for issue in issues if issue["severity"] == "fail"]
        for issue in failures:
            print(f"FAIL {issue['source']}.{issue['field']}: {issue['message']}")
    return 0 if not [i for i in issues if i["severity"] == "fail"] else 1


def cmd_verify_engine(args) -> int:
    from .engines import probe_render, status_chain

    if args.status:
        result = status_chain(args.engine, deep=args.deep)
    else:
        result = probe_render(args.engine)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    if args.status:
        return 0
    return 0 if result.get("verified") else 1


def cmd_design(args) -> int:
    """Design Constitution, tokens, adapters and compliance audits."""
    from .design import (
        ADAPTERS,
        DesignPolicy,
        audit_artifacts,
        audit_batch,
        design_report,
        enforce_design,
        get_adapter,
        load_constitution,
        load_tokens,
        verify_all_presets,
    )
    from .qa.report import to_markdown, write_report

    command = args.design_command
    if command == "constitution":
        data = load_constitution().as_dict()
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(f"Design Constitution v{data['version']} ({data['status']})")
            print(f"  path: {data['path']}")
            print(f"  default enforcement: {data['default_enforcement']}")
            print(f"  fixed fonts: {data['fixed_fonts']['latin']} + {data['fixed_fonts']['cjk']}")
            print(f"  prohibited palettes: {', '.join(data['prohibited_palettes'])}")
        return 0

    if command == "verify-presets":
        report = verify_all_presets()
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(f"Constitution: {report['verdict']}")
            for row in report["presets"]:
                print(f"  {row['preset']:18} {row['status']}")
                for issue in row["issues"]:
                    print(f"    {issue['severity']}: {issue['code']}: {issue['message']}")
        return 0 if report["verdict"] == "PASS" else 1

    if command == "tokens":
        tokens = load_tokens(args.preset, level=args.level)
        data = tokens.as_dict()
        if args.out:
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
            print(str(out))
        else:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0

    if command == "adapters":
        names = sorted(set(ADAPTERS))
        if args.json:
            print(json.dumps(names, indent=2))
        else:
            print("\n".join(names))
        return 0

    if command == "theme":
        tokens = load_tokens(args.preset, level=args.level)
        adapter = get_adapter(args.adapter, tokens)
        if args.adapter in ("matplotlib", "seaborn"):
            data = adapter.rc()
        elif args.adapter == "plotly":
            data = adapter.template()
        elif args.adapter == "altair":
            data = adapter.config()
        elif args.adapter == "svg":
            data = adapter.css()
        elif args.adapter in ("threejs", "three.js"):
            data = adapter.javascript()
        else:
            data = adapter.theme()
        text = data if isinstance(data, str) else json.dumps(
            data, indent=2, ensure_ascii=False, default=str)
        if args.out:
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text if text.endswith("\n") else text + "\n",
                           encoding="utf-8")
            print(str(out))
        else:
            print(text)
        return 0

    if command in ("audit", "batch"):
        policy = DesignPolicy(level=args.level)
        tokens = load_tokens(args.preset, level=args.level)
        if command == "batch":
            checks = audit_batch(args.paths, policy=policy)
            context = {"batch": list(args.paths), "preset": tokens.id,
                       "level": policy.level.value}
        else:
            checks = audit_artifacts(args.paths, tokens, policy=policy,
                                     live_font_audited=False)
            context = {"artifacts": list(args.paths), "preset": tokens.id,
                       "level": policy.level.value}
        report = design_report(checks, context)
        result = enforce_design(checks, policy)
        report["enforcement"] = result.as_dict()
        if args.json_out:
            print(str(write_report(report, args.json_out)))
        if args.markdown_out:
            Path(args.markdown_out).write_text(
                to_markdown(report, "Design Compliance"), encoding="utf-8")
            print(str(args.markdown_out))
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        elif not args.json_out and not args.markdown_out:
            print(to_markdown(report, "Design Compliance"))
        return 0 if result.accepted else 1

    raise SystemExit(f"unknown design command: {command}")


# --------------------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gsvi", description="GeoScience Visual Intelligence tools")
    parser.add_argument("--version", action="version", version=f"gsvi {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("env", help="check Python, packages, fonts and engines")
    p.add_argument("--deep", action="store_true", help="probe R packages too")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_env)

    p = sub.add_parser("palette-analyze", help="measure palette accessibility")
    p.add_argument("--id", action="append", help="palette id (repeatable)")
    p.add_argument("--kind", choices=["sequential", "diverging", "qualitative", "cyclic", "terrain", "density"])
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_palette_analyze)

    p = sub.add_parser("palette-preview", help="render palette preview sheets")
    p.add_argument("--id", action="append")
    p.add_argument("--kind", choices=["sequential", "diverging", "qualitative", "cyclic", "terrain", "density"])
    p.add_argument("--out", default="palettes/preview")
    p.add_argument("--preset", default="nature")
    p.set_defaults(func=cmd_palette_preview)

    p = sub.add_parser("font-check", help="check font availability and CJK coverage")
    p.add_argument("--preset", default="nature")
    p.add_argument("--all-presets", action="store_true")
    p.add_argument("--preview", help="write a font specimen PNG")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_font_check)

    p = sub.add_parser("preset", help="export a design preset for an engine")
    p.add_argument("--name", required=True)
    p.add_argument("--format", choices=["rc", "plotly", "ggplot", "css", "tokens"], default="rc")
    p.add_argument("--out")
    p.set_defaults(func=cmd_preset)

    p = sub.add_parser("engines", help="query the engine capability registry")
    p.add_argument("--capability")
    p.add_argument("--language")
    p.add_argument("--category")
    p.add_argument("--gradient")
    p.add_argument("--three-d", dest="three_d")
    p.add_argument("--available", action="store_true")
    p.add_argument("--deep", action="store_true")
    p.add_argument("--matrix", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--out")
    p.set_defaults(func=cmd_engines)

    p = sub.add_parser("qa", help="inspect images/PDFs and write an evidence report")
    p.add_argument("paths", nargs="+")
    p.add_argument("--dpi", type=float)
    p.add_argument("--json", action="store_true", help="print the report as JSON")
    p.add_argument("--json-out")
    p.add_argument("--markdown-out")
    p.set_defaults(func=cmd_qa)

    p = sub.add_parser("regression", help="perceptual image regression")
    rsub = p.add_subparsers(dest="reg_command", required=True)
    q = rsub.add_parser("check")
    q.add_argument("--baseline", required=True)
    q.add_argument("--current", required=True)
    q.add_argument("--exclude", action="append", default=[],
                   help="relative path prefix to skip (repeatable)")
    q.add_argument("--json-out")
    q.set_defaults(func=cmd_regression)
    q = rsub.add_parser("capture")
    q.add_argument("--source", required=True)
    q.add_argument("--baseline", required=True)
    q.add_argument("--overwrite", action="store_true")
    q.add_argument("--exclude", action="append", default=[],
                   help="relative path prefix to skip (repeatable)")
    q.set_defaults(func=cmd_regression)
    q = rsub.add_parser("compare")
    q.add_argument("--a", required=True)
    q.add_argument("--b", required=True)
    q.add_argument("--json-out")
    q.set_defaults(func=cmd_regression)

    p = sub.add_parser("install-skills", help="link or copy skills into a Claude skills directory")
    p.add_argument("--target", required=True)
    p.add_argument("--copy", action="store_true", help="copy instead of symlink")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_install_skills)

    p = sub.add_parser("plan", help="build a structured Figure Plan")
    p.add_argument("question")
    p.add_argument("--data-kind", default="tabular",
                   choices=["tabular", "array", "raster", "vector", "volume", "dataset"])
    p.add_argument("--rows", type=int)
    p.add_argument("--spatial", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--time", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--crs", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--visual-system",
                   choices=["cute", "academic", "nature-editorial", "modern-data"])
    p.add_argument("--preset")
    p.add_argument("--journal")
    p.add_argument("--panels", type=int, default=1)
    p.add_argument("--three-d", dest="three_d", action="store_true")
    p.add_argument("--format", dest="formats", action="append",
                   default=None, help="output format (repeatable)")
    p.add_argument("--width", type=float)
    p.add_argument("--dpi", type=int, default=300)
    p.add_argument("--json", action="store_true")
    p.add_argument("--json-out")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("systems", help="list the four visual systems")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_systems)

    p = sub.add_parser("sources", help="list or inspect the data-source registry")
    p.add_argument("--id")
    p.add_argument("--health", action="store_true",
                   help="report local cache status (no network probe)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_sources)

    p = sub.add_parser("verify-engine", help="probe one engine with a real render")
    p.add_argument("engine")
    p.add_argument("--status", action="store_true",
                   help="show the status chain without rendering")
    p.add_argument("--deep", action="store_true")
    p.set_defaults(func=cmd_verify_engine)

    p = sub.add_parser(
        "design",
        help="Design Constitution, tokens, rendering adapters and compliance audit")
    dsub = p.add_subparsers(dest="design_command", required=True)

    q = dsub.add_parser("constitution", help="show the mandatory Design Constitution")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_design)

    q = dsub.add_parser("verify-presets", help="validate every shipped preset")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_design)

    q = dsub.add_parser("tokens", help="print the resolved DesignTokens")
    q.add_argument("--preset", default="nature")
    q.add_argument("--level", choices=["strict", "standard", "custom"], default="strict")
    q.add_argument("--out")
    q.set_defaults(func=cmd_design)

    q = dsub.add_parser("adapters", help="list rendering adapters")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_design)

    q = dsub.add_parser("theme", help="export an adapter theme")
    q.add_argument("--preset", default="nature")
    q.add_argument("--level", choices=["strict", "standard", "custom"], default="strict")
    q.add_argument("--adapter", required=True,
                   choices=["matplotlib", "seaborn", "plotly", "altair", "svg",
                            "threejs", "three.js"])
    q.add_argument("--out")
    q.set_defaults(func=cmd_design)

    for name, help_text in (
        ("audit", "audit rendered artifacts for design compliance"),
        ("batch", "audit cross-figure design consistency from sidecars"),
    ):
        q = dsub.add_parser(name, help=help_text)
        q.add_argument("paths", nargs="+")
        q.add_argument("--preset", default="nature")
        q.add_argument("--level", choices=["strict", "standard", "custom"],
                       default="strict")
        q.add_argument("--json", action="store_true")
        q.add_argument("--json-out")
        q.add_argument("--markdown-out")
        q.set_defaults(func=cmd_design)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 2
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
