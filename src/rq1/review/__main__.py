"""V-02 command line. `python -m rq1.review init|serve` from the repository root (PYTHONPATH=src).

  register  list a store in the store registry out/review/registry.json (T23.25 a; a store that is not registered refuses to open)
  init   create the Owner profile of a validation store (asks for the passphrase on the terminal)
  serve  run the review application, with the T23 reporting workflow, on http://127.0.0.1:<port>/
         (SDG validation episodes of the T-21 run for T22 batches)
"""
from __future__ import annotations

import argparse
import getpass
from pathlib import Path

from rq1.review.frame import SdgFrame
from rq1.review.registry import StoreRegistry
from rq1.workflow.demo import SdgDemoSource
from rq1.workflow.display import DEFAULT_TZ, local_text
from rq1.workflow.server import make_server
from rq1.workflow.store import WorkflowStore


def demo_users(store: WorkflowStore, passphrase) -> list[str]:
    """D-72 R9: one area manager of every demo area and one safety manager per demo establishment (pseudonymous)."""
    areas = sorted(store.areas())
    ests = sorted(store.establishments())
    made = [store.add_user("am_demo", ["area_manager"], None, areas, passphrase("am_demo"))["user_id"]]
    for k, est in enumerate(ests):
        name = "sm_demo" if k == 0 else f"sm_demo{k + 1}"
        made.append(store.add_user(name, ["safety_manager"], est, [], passphrase(name))["user_id"])
    return made


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m rq1.review")
    sub = parser.add_subparsers(dest="command", required=True)
    reg = sub.add_parser("register", help="list a store in out/review/registry.json (T23.25 a)")
    reg.add_argument("--store", required=True)
    init = sub.add_parser("init", help="create the Owner profile")
    init.add_argument("--store", default="out/review/main")
    init.add_argument("--owner", required=True, help="the Owner's pseudonym")
    users = sub.add_parser("demo-users", help="D-72 R9: create the role-play accounts am_demo and sm_demo (passphrases typed here)")
    users.add_argument("--store", required=True)
    serve = sub.add_parser("serve", help="run the review application on 127.0.0.1")
    serve.add_argument("--store", default="out/review/main")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--root", default=".", help="repository root holding out/ and data/")
    serve.add_argument("--configuration", default="BL-6")
    serve.add_argument("--display-tz", default=DEFAULT_TZ,
                       help="time zone the pages show times in (D-77 O7; display only, never stored), e.g. America/New_York")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.command == "register":
        StoreRegistry.default().register(Path(args.store))
        print(f"{args.store} is listed in {StoreRegistry.default().path}.")
        return
    store = WorkflowStore(Path(args.store))
    if args.command == "init":
        first = getpass.getpass("Owner passphrase: ")
        if first != getpass.getpass("Repeat: "):
            raise SystemExit("The passphrases differ.")
        store.create_owner(args.owner, first)
        print(f"Owner profile created in {args.store}.")
        return
    if args.command == "demo-users":
        demo_users(store, lambda who: getpass.getpass(f"Passphrase for {who}: "))
        print("Role-play accounts created: am_demo (area manager of every demo area), sm_demo (safety manager of every demo "
              "establishment). Role-play accounts; one person may play several roles in this demo.")
        return
    if ((store.demo_manifest() or {}).get("source_path") or "").startswith("r0_render_"):
        # D-72 render store: no SDG review frame and no SDG demo source (the legacy S0 index is never loaded)
        server = make_server(store, {}, port=args.port, demo_source=None)
    else:
        frames = {args.configuration: SdgFrame(args.root, args.configuration)}
        server = make_server(store, frames, port=args.port, demo_source=lambda: SdgDemoSource(args.root))
    local_text("2026-01-01T00:00:00.000000Z", args.display_tz)  # an unknown time zone stops here
    server.display_tz = args.display_tz  # D-77 O7: display only
    print(f"Review application on http://127.0.0.1:{server.server_address[1]}/  (Ctrl-C stops it)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
