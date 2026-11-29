"""ack-kit-content: extract, generate and validate the kit's control content."""

import argparse
import json
import sys
from pathlib import Path

from ack_kit_content import assessment, extract_bsi, generate, validate
from ack_kit_content.ids import kit_uuid
from ack_kit_content.paths import ASSESSMENT


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ack-kit-content", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    extract = sub.add_parser(
        "extract", help="rebuild the catalogue subset from the pinned BSI files"
    )
    extract.add_argument(
        "--source",
        type=Path,
        help="directory with the BSI catalogue and mapping files; default: download them",
    )
    gen = sub.add_parser("generate", help="regenerate the initiative, assignments and table")
    gen.add_argument("--check", action="store_true", help="fail if a generated file is stale")
    sub.add_parser("validate", help="schemas, cross-references, UUIDs, ID allowlist and seeds")
    sub.add_parser("assess", help="score the seeded apps with the reference scorer (JSON)")
    uuid = sub.add_parser("uuid", help="print the kit UUID for one or more logical names")
    uuid.add_argument("names", nargs="+")
    args = parser.parse_args(argv)

    if args.command == "extract":
        print(extract_bsi.run(args.source))
    elif args.command == "generate":
        stale = generate.run(check=args.check)
        for path in stale:
            print(f"{'stale' if args.check else 'wrote'} {path.as_posix()}")
        if args.check and stale:
            print("run: uv run ack-kit-content generate", file=sys.stderr)
            return 1
    elif args.command == "validate":
        found = validate.problems()
        for problem in found:
            print(problem)
        print(f"{len(found)} problem(s)", file=sys.stderr)
        return 1 if found else 0
    elif args.command == "assess":
        if not ASSESSMENT.exists():
            print(f"no assessment seeds at {ASSESSMENT}", file=sys.stderr)
            return 1
        print(json.dumps(assessment.assess_seeds(), indent=2))
    elif args.command == "uuid":
        for name in args.names:
            print(kit_uuid(name), name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
