"""
Main CLI for ledger-watcher.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .downloader import BundleDownloader
from .verifier import BundleVerifier
from .append_only_check import AppendOnlyChecker


def cmd_download(args):
    """Download a bundle."""
    downloader = BundleDownloader(
        remote_url=args.remote_url,
        cache_dir=args.cache_dir
    )

    print(f"📥 Downloading bundle for {args.date}...")

    try:
        result = downloader.download_bundle(args.date)
        print(f"✅ Bundle downloaded to {result['bundle_dir']}")
        print(f"   Files: {', '.join(result['files'].keys())}")
        return 0
    except Exception as e:
        print(f"❌ Download failed: {e}", file=sys.stderr)
        return 1


def cmd_verify(args):
    """Verify a bundle."""
    verifier = BundleVerifier()

    print(f"🔍 Verifying bundle at {args.bundle_dir}...")

    result = verifier.verify_bundle(args.bundle_dir)

    if result["success"]:
        print("✅ Verification PASSED")
        print(f"   Date: {result['date']}")
        print(f"   Daily Root: {result['daily_root']}")
        print(f"   Records: {result['total_records']}")
        print(f"   Files: {', '.join(result['records_files'])}")
        return 0
    else:
        print("❌ Verification FAILED")
        print(f"   Error: {result['error']}")
        return 1


def cmd_check_chain(args):
    """Check append-only chain."""
    checker = AppendOnlyChecker(cache_dir=args.cache_dir)

    print(f"🔗 Checking append-only chain...")

    report = checker.generate_chain_report(
        start_date=args.start_date,
        end_date=args.end_date
    )

    print(report)

    # Save to file if requested
    if args.output:
        with open(args.output, 'w') as f:
            f.write(report)
        print(f"\n📄 Report saved to {args.output}")

    return 0


def cmd_watch(args):
    """Watch mode: download and verify latest bundle."""
    downloader = BundleDownloader(
        remote_url=args.remote_url,
        cache_dir=args.cache_dir
    )
    verifier = BundleVerifier()

    print(f"👀 Watch mode: checking {args.date}...")

    try:
        # Download if not cached
        cached = downloader.get_cached_bundle(args.date)
        if not cached:
            print(f"📥 Downloading bundle for {args.date}...")
            result = downloader.download_bundle(args.date)
            bundle_dir = result["bundle_dir"]
        else:
            print(f"📂 Using cached bundle")
            bundle_dir = cached["bundle_dir"]

        # Verify
        print(f"🔍 Verifying...")
        result = verifier.verify_bundle(bundle_dir)

        if result["success"]:
            print("✅ Verification PASSED")
            print(f"   Daily Root: {result['daily_root']}")
            print(f"   Records: {result['total_records']}")

            # Save to status file
            status = {
                "date": args.date,
                "status": "ok",
                "daily_root": result['daily_root'],
                "total_records": result['total_records']
            }

            status_path = Path(args.cache_dir) / "status.json"
            with open(status_path, 'w') as f:
                json.dump(status, f, indent=2)

            return 0
        else:
            print("❌ Verification FAILED")
            print(f"   Error: {result['error']}")
            return 1

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Watcher for verifiable transparent ledger platform"
    )

    parser.add_argument(
        "--cache-dir",
        default="./cache",
        help="Cache directory for downloaded bundles"
    )

    subparsers = parser.add_subparsers(dest="command", help="Command")

    # Download command
    download_parser = subparsers.add_parser("download", help="Download a bundle")
    download_parser.add_argument("--remote-url", required=True, help="Remote publisher URL")
    download_parser.add_argument("--date", required=True, help="Date (YYYY-MM-DD)")

    # Verify command
    verify_parser = subparsers.add_parser("verify", help="Verify a bundle")
    verify_parser.add_argument("--bundle-dir", required=True, help="Path to bundle directory")

    # Check chain command
    chain_parser = subparsers.add_parser("check-chain", help="Check append-only chain")
    chain_parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    chain_parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")
    chain_parser.add_argument("--output", help="Output report file")

    # Watch command
    watch_parser = subparsers.add_parser("watch", help="Watch mode: download and verify")
    watch_parser.add_argument("--remote-url", required=True, help="Remote publisher URL")
    watch_parser.add_argument("--date", required=True, help="Date (YYYY-MM-DD)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Dispatch command
    if args.command == "download":
        return cmd_download(args)
    elif args.command == "verify":
        return cmd_verify(args)
    elif args.command == "check-chain":
        return cmd_check_chain(args)
    elif args.command == "watch":
        return cmd_watch(args)
    else:
        print(f"Unknown command: {args.command}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
