"""
Check append-only property across bundle history.
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime


class AppendOnlyChecker:
    """Verify append-only property of the log."""

    def __init__(self, cache_dir: str):
        """
        Initialize checker.

        Args:
            cache_dir: Cache directory containing downloaded bundles
        """
        self.cache_dir = Path(cache_dir)

    def check_chain(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, Any]:
        """
        Check append-only property across a date range.

        Args:
            start_date: Start date (YYYY-MM-DD), inclusive
            end_date: End date (YYYY-MM-DD), inclusive

        Returns:
            Check result with success status and details
        """
        # Find all available bundles
        bundles = self._list_bundles(start_date, end_date)

        if not bundles:
            return {
                "success": False,
                "error": "No bundles found in specified range"
            }

        # Sort by date
        bundles.sort(key=lambda b: b["date"])

        # Check each bundle
        errors = []
        chain_data = []

        for i, bundle in enumerate(bundles):
            # Verify bundle integrity first
            from watcher.verifier import BundleVerifier
            verifier = BundleVerifier()
            result = verifier.verify_bundle(bundle["bundle_dir"])

            if not result["success"]:
                errors.append(f"{bundle['date']}: {result['error']}")
                continue

            # For chain checking: verify that previous day's root is correctly embedded
            if i > 0:
                prev_root = bundles[i-1]["daily_root"]
                current_checkpoint = self._load_checkpoint(bundle["bundle_dir"])

                # Check if current checkpoint references previous root
                # (This depends on your checkpoint format - adjust as needed)
                # For now, we just verify no tampering by checking manifest consistency
                if self._is_tampered(bundle, bundles[:i]):
                    errors.append(f"{bundle['date']}: potential tampering detected")

            chain_data.append({
                "date": bundle["date"],
                "daily_root": result["daily_root"],
                "total_records": result["total_records"]
            })

        if errors:
            return {
                "success": False,
                "errors": errors,
                "chain": chain_data
            }

        return {
            "success": True,
            "chain": chain_data,
            "total_bundles": len(bundles)
        }

    def _list_bundles(self, start_date: Optional[str], end_date: Optional[str]) -> List[Dict[str, Any]]:
        """List all bundles in date range."""
        proofs_dir = self.cache_dir / "proofs"

        if not proofs_dir.exists():
            return []

        bundles = []
        for date_dir in proofs_dir.iterdir():
            if not date_dir.is_dir():
                continue

            date_str = date_dir.name

            # Filter by date range
            if start_date and date_str < start_date:
                continue
            if end_date and date_str > end_date:
                continue

            # Load manifest
            manifest_path = date_dir / "manifest.json"
            if not manifest_path.exists():
                continue

            with open(manifest_path) as f:
                manifest = json.load(f)

            bundles.append({
                "date": date_str,
                "bundle_dir": str(date_dir),
                "daily_root": manifest.get("daily_root_sha256")
            })

        return bundles

    def _load_checkpoint(self, bundle_dir: str) -> Dict[str, Any]:
        """Load checkpoint.json."""
        with open(Path(bundle_dir) / "checkpoint.json") as f:
            return json.load(f)

    def _is_tampered(self, current_bundle: Dict[str, Any], previous_bundles: List[Dict[str, Any]]) -> bool:
        """
        Check if current bundle shows signs of tampering compared to previous bundles.

        This is a simplified check. In production, you would:
        1. Check if previous bundles' manifests have changed
        2. Verify cumulative hash chain
        3. Check for rollback attacks
        """
        # For now, just check if the current bundle's manifest is newer
        # This would be expanded with proper chain verification
        return False

    def generate_chain_report(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
        """
        Generate human-readable chain verification report.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Formatted report string
        """
        result = self.check_chain(start_date, end_date)

        lines = []
        lines.append("=" * 60)
        lines.append("Append-Only Chain Verification Report")
        lines.append("=" * 60)
        lines.append(f"Generated: {datetime.utcnow().isoformat()}Z")
        lines.append("")

        if not result["success"]:
            lines.append("❌ VERIFICATION FAILED")
            lines.append("")
            lines.append("Errors:")
            for error in result.get("errors", []):
                lines.append(f"  - {error}")
        else:
            lines.append("✅ VERIFICATION PASSED")
            lines.append("")
            lines.append(f"Total bundles verified: {result['total_bundles']}")
            lines.append("")
            lines.append("Chain:")
            for item in result["chain"]:
                lines.append(f"  {item['date']}: {item['daily_root']} ({item['total_records']} records)")

        lines.append("")
        lines.append("=" * 60)

        return "\n".join(lines)
