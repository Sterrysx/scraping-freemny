from __future__ import annotations

import argparse


def main() -> int:
	parser = argparse.ArgumentParser(description="PC arbitrage placeholder entrypoint")
	parser.add_argument("--catalog", action="store_true", help="Run catalog mode")
	parser.add_argument("--query", action="store_true", help="Run query mode")
	args = parser.parse_args()

	if args.catalog:
		print("Catalog mode placeholder")
		return 0

	if args.query:
		print("Query mode placeholder")
		return 0

	parser.print_help()
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
