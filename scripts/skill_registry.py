from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_runtime.skills import SkillRegistry


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage signed mobile agent skills")
    sub = parser.add_subparsers(dest="command", required=True)
    sign = sub.add_parser("sign")
    sign.add_argument("path", type=Path)
    import_parser = sub.add_parser("import")
    import_parser.add_argument("path", type=Path)
    import_parser.add_argument("--registry", type=Path, default=Path("skills/installed"))
    list_parser = sub.add_parser("list")
    list_parser.add_argument("--registry", type=Path, default=Path("skills/installed"))
    args = parser.parse_args()
    registry = SkillRegistry(getattr(args, "registry", Path("skills/installed")))
    if args.command == "sign":
        print(registry.sign_file(args.path))
    elif args.command == "import":
        print(json.dumps(registry.import_file(args.path), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(registry.list(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
