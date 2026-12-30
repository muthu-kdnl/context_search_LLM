"""python -m ctxsearch.cli ingest | search "query" [-k 5] | stats"""
import argparse
import json

from .engine import Engine


def main():
    p = argparse.ArgumentParser(prog="ctxsearch")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest")
    sub.add_parser("stats")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=5)
    args = p.parse_args()

    engine = Engine()
    if args.cmd == "ingest":
        print(json.dumps(engine.ingest(), indent=2))
    elif args.cmd == "stats":
        print(json.dumps(engine.stats(), indent=2))
    else:
        for hit in engine.search(args.query, args.k):
            print(f"[{hit['score']:.3f}] {hit['path']} (chunk {hit['chunk']})")
            print(f"    {hit['text'][:200]}\n")


if __name__ == "__main__":
    main()
