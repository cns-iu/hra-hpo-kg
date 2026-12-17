"""Command line interface: `hra-hpo-kg <step>` (see `hra-hpo-kg --help`). `run.sh` calls the steps in order."""

from __future__ import annotations

import argparse
import logging
import sys
import time


def _download(args: argparse.Namespace) -> None:
    from .download import download

    download(args.only or None, force=args.force)


def _check_updates(args: argparse.Namespace) -> None:
    from .download import check_updates

    print(f"{'source':<12} {'built from':<24} newest available")
    for source, have, newest in check_updates():
        flag = "" if newest in (have, "latest") else "   <- update available"
        print(f"{source:<12} {have:<24} {newest}{flag}")


def _extract(args: argparse.Namespace) -> None:
    from .hra import extract

    extract(force=args.force)


def _build(args: argparse.Namespace) -> None:
    from .build import build

    build(args.variants)


def _rdf(args: argparse.Namespace) -> None:
    from .writers.rdf import write_rdf

    for variant in args.variants:
        write_rdf(variant)


def _validate(args: argparse.Namespace) -> None:
    from .validate import validate

    ok = all(validate(v) for v in args.variants)
    if not ok:
        sys.exit(1)


def _report(args: argparse.Namespace) -> None:
    from .report import report

    report(args.variants)


def _site(args: argparse.Namespace) -> None:
    from .site import build_site

    build_site()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="hra-hpo-kg", description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("download", help="download sources into data/raw and write the manifest")
    p.add_argument("--only", nargs="*", help="only these sources (e.g. hpo sssom)")
    p.add_argument("--force", action="store_true", help="download even if up to date")
    p.set_defaults(func=_download)

    p = sub.add_parser("check-updates", help="compare downloaded versions with the newest releases")
    p.set_defaults(func=_check_updates)

    p = sub.add_parser("extract", help="extract HRA tables from the HRA graphs (SPARQL) into data/work/hra")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=_extract)

    variants = ["light", "enriched"]
    for name, func, help_ in [
        ("build", _build, "build KGX nodes/edges (TSV + JSON Lines + KGX JSON)"),
        ("rdf", _rdf, "write RDF (plain, RDF 1.2, reified) from the KGX files"),
        ("validate", _validate, "validate the KGX files against Biolink and internal checks"),
        ("report", _report, "run the report queries and write reports/"),
    ]:
        p = sub.add_parser(name, help=help_)
        p.add_argument("variants", nargs="*", metavar="variant", help="light and/or enriched (default: both)")
        p.set_defaults(func=func)

    p = sub.add_parser("site", help="build the GitHub Pages site (docs/) and the HRA DO folder (hra-do/)")
    p.set_defaults(func=_site)

    args = parser.parse_args(argv)
    if hasattr(args, "variants"):
        args.variants = args.variants or variants
        unknown = set(args.variants) - set(variants)
        if unknown:
            parser.error(f"unknown variant(s) {sorted(unknown)}; choose from {variants}")
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    start = time.time()
    args.func(args)
    logging.getLogger("hra_hpo_kg").info("%s finished in %.1f s", args.command, time.time() - start)


if __name__ == "__main__":
    main()
