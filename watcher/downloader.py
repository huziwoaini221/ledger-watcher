"""
Download bundles from remote publisher.
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, Any, Optional
from urllib.request import urlopen, Request
from urllib.error import URLError


class BundleDownloader:
    """Download proof bundles from remote URL."""

    def __init__(self, remote_url: str, cache_dir: str):
        """
        Initialize downloader.

        Args:
            remote_url: Base URL of publisher (e.g., https://example.com/ledger-publisher)
            cache_dir: Local cache directory for downloaded bundles
        """
        self.remote_url = remote_url.rstrip('/')
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def download_bundle(self, date: str) -> Dict[str, Any]:
        """
        Download a full bundle for a specific date.

        Args:
            date: Date string (YYYY-MM-DD)

        Returns:
            Dictionary with bundle metadata
        """
        bundle_url = f"{self.remote_url}/proofs/{date}/"
        bundle_dir = self.cache_dir / "proofs" / date
        bundle_dir.mkdir(parents=True, exist_ok=True)

        # Files to download
        files = [
            "manifest.json",
            "checkpoint.json",
            "daily_root.txt",
            "core_spec.json",
            "profile.json"
        ]

        # Find all records-*.jsonl files by checking manifest first
        try:
            manifest_data = self._download_json(f"{bundle_url}manifest.json")
            manifest_path = bundle_dir / "manifest.json"

            # Save manifest
            with open(manifest_path, 'w') as f:
                json.dump(manifest_data, f, indent=2)

            # Download records files
            for file_info in manifest_data.get("files", []):
                if file_info["path"].startswith("records-"):
                    files.append(file_info["path"])
        except Exception as e:
            raise RuntimeError(f"Failed to download manifest: {e}")

        # Download all files
        downloaded = {}
        for filename in files:
            url = f"{bundle_url}{filename}"
            local_path = bundle_dir / filename

            try:
                data = self._download_file(url)
                with open(local_path, 'wb') as f:
                    f.write(data)

                # Verify hash if in manifest
                if filename in [f["path"] for f in manifest_data.get("files", [])]:
                    file_info = next(f for f in manifest_data["files"] if f["path"] == filename)
                    computed_hash = hashlib.sha256(data).hexdigest()

                    if computed_hash != file_info["sha256"]:
                        raise RuntimeError(
                            f"Hash mismatch for {filename}: "
                            f"expected {file_info['sha256']}, got {computed_hash}"
                        )

                downloaded[filename] = local_path
            except Exception as e:
                raise RuntimeError(f"Failed to download {filename}: {e}")

        return {
            "date": date,
            "bundle_dir": str(bundle_dir),
            "files": downloaded,
            "manifest": manifest_data
        }

    def _download_file(self, url: str) -> bytes:
        """Download file as bytes."""
        req = Request(url, headers={'User-Agent': 'ledger-watcher/1.0'})
        with urlopen(req, timeout=30) as response:
            return response.read()

    def _download_json(self, url: str) -> Dict[str, Any]:
        """Download and parse JSON file."""
        data = self._download_file(url)
        return json.loads(data.decode('utf-8'))

    def list_available_dates(self) -> list[str]:
        """
        List all available bundle dates from remote.

        This is a simple implementation that checks for specific dates.
        In production, you might implement a directory listing API.
        """
        # For now, return empty list - implement as needed
        # Could scan a date range or check an index file
        return []

    def get_cached_bundle(self, date: str) -> Optional[Dict[str, Any]]:
        """
        Get bundle from cache if available.

        Args:
            date: Date string (YYYY-MM-DD)

        Returns:
            Bundle info if cached, None otherwise
        """
        manifest_path = self.cache_dir / "proofs" / date / "manifest.json"

        if not manifest_path.exists():
            return None

        with open(manifest_path) as f:
            manifest = json.load(f)

        return {
            "date": date,
            "bundle_dir": str(self.cache_dir / "proofs" / date),
            "manifest": manifest
        }
