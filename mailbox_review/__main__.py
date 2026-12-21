"""Run `python -m mailbox_review --help`."""
import argparse
import sys
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from .providers import (ReadAPI, ReviewError, gmail_scan, outlook_scan, google_token,
                        outlook_token, GMAIL, GRAPH)
from .analysis import summarize
from .demo import demo_scan
from .report import render, write_report

def main(argv=None):
    parser = argparse.ArgumentParser(description="Review your own inbox for potential accounts and mailing lists; read-only.")
    parser.add_argument("provider", choices=["demo", "gmail", "outlook"])
    parser.add_argument("--google-client", type=Path, help="Google Desktop OAuth client JSON file (Gmail only)")
    parser.add_argument("--microsoft-client-id", help="Entra public desktop application ID (Outlook only)")
    parser.add_argument("--days", type=int, default=365, help="Lookback in days (default: 365)")
    parser.add_argument("--limit", type=int, default=1000, help="Maximum Gmail IDs or Outlook messages per folder (default: 1000)")
    parser.add_argument("--output", type=Path, help="Private report HTML path; must not exist")
    parser.add_argument("--open", action="store_true", help="Open the saved local report in your browser")
    args = parser.parse_args(argv)
    if not 1 <= args.days <= 3650 or not 1 <= args.limit <= 20000:
        parser.error("days must be 1–3650 and limit 1–20000")
    if args.provider == "gmail" and not args.google_client:
        parser.error("Gmail needs --google-client. See docs/mailbox-review.md.")
    if args.provider == "outlook" and not args.microsoft_client_id:
        parser.error("Outlook needs --microsoft-client-id. See docs/mailbox-review.md.")
    output = args.output or Path.home() / ".shadowsec" / ("review-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f") + ".html")
    try:
        if args.provider == "demo":
            scan = demo_scan()
        elif args.provider == "gmail":
            scan = gmail_scan(ReadAPI(GMAIL, google_token(args.google_client)), args.days, args.limit)
        else:
            scan = outlook_scan(ReadAPI(GRAPH, outlook_token(args.microsoft_client_id)), args.days, args.limit)
        summary = summarize(scan.records)
        path = write_report(output, render(scan, summary, args.provider))
    except ReviewError as exc:
        print("ShadowSec:", exc, file=sys.stderr)
        return 1
    except ImportError:
        print("Install the optional authentication dependencies: pip install -r requirements-mailbox.txt", file=sys.stderr)
        return 1
    except FileExistsError:
        print("Output already exists. Select a new filename.", file=sys.stderr)
        return 1
    except Exception:
        # Auth/network exceptions may contain credential-bearing URLs or message metadata.
        # Fail closed with no partial report or traceback unless user debugs locally.
        print("Scan failed. Verify your app registration, consent, connectivity and output path; no partial report is saved by the scan.", file=sys.stderr)
        return 1
    print(f"Reviewed {len(scan.records)} messages; {len(summary['subscriptions'])} list groups; {len(summary['accounts'])} possible account domains.")
    if scan.warnings or scan.truncated:
        print("Coverage warnings are included in the report.")
    print("Private report:", path)
    if args.open:
        webbrowser.open(path.as_uri())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
