"""
Verify bundle integrity and correctness.
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, Any


class BundleVerifier:
    """Verify proof bundle integrity."""

    def verify_bundle(self, bundle_dir: str) -> Dict[str, Any]:
        """
        Verify all aspects of a bundle.

        Args:
            bundle_dir: Path to bundle directory

        Returns:
            Verification result with success status and details
        """
        bundle_path = Path(bundle_dir)

        # Check required files exist
        required_files = [
            "manifest.json",
            "checkpoint.json",
            "daily_root.txt",
            "core_spec.json",
            "profile.json",
        ]

        missing_files = []
        for filename in required_files:
            if not (bundle_path / filename).exists():
                missing_files.append(filename)

        if missing_files:
            return {
                "success": False,
                "error": f"Missing required files: {missing_files}"
            }

        # Load manifest
        with open(bundle_path / "manifest.json") as f:
            manifest = json.load(f)

        # Verify file hashes
        hash_errors = []
        for file_info in manifest.get("files", []):
            file_path = bundle_path / file_info["path"]
            if not file_path.exists():
                hash_errors.append(f"{file_info['path']}: file not found")
                continue

            with open(file_path, 'rb') as f:
                file_data = f.read()

            computed_hash = hashlib.sha256(file_data).hexdigest()
            if computed_hash != file_info["sha256"]:
                hash_errors.append(
                    f"{file_info['path']}: hash mismatch "
                    f"(expected {file_info['sha256']}, got {computed_hash})"
                )

        if hash_errors:
            return {
                "success": False,
                "error": f"Hash verification failed: {hash_errors}"
            }

        # Verify daily root matches manifest
        with open(bundle_path / "daily_root.txt") as f:
            daily_root = f.read().strip()

        if daily_root != manifest.get("daily_root_sha256"):
            return {
                "success": False,
                "error": f"Daily root mismatch: manifest says {manifest['daily_root_sha256']}, file says {daily_root}"
            }

        # Verify checkpoint consistency
        with open(bundle_path / "checkpoint.json") as f:
            checkpoint = json.load(f)

        if checkpoint.get("daily_root") != daily_root:
            return {
                "success": False,
                "error": f"Checkpoint daily_root mismatch: checkpoint says {checkpoint.get('daily_root')}, file says {daily_root}"
            }

        # Verify records exist and are valid JSONL
        records_files = list(bundle_path.glob("records-*.jsonl"))
        if not records_files:
            return {
                "success": False,
                "error": "No records-*.jsonl files found"
            }

        # Count total records
        total_records = 0
        for records_file in records_files:
            with open(records_file) as f:
                for line in f:
                    if line.strip():
                        total_records += 1
                        # Verify it's valid JSON
                        try:
                            json.loads(line)
                        except json.JSONDecodeError as e:
                            return {
                                "success": False,
                                "error": f"Invalid JSON in {records_file.name}: {e}"
                            }

        return {
            "success": True,
            "bundle_dir": str(bundle_dir),
            "date": manifest.get("date"),
            "daily_root": daily_root,
            "total_records": total_records,
            "records_files": [f.name for f in records_files],
            "manifest_version": manifest.get("version")
        }

    def compute_root_from_records(self, bundle_dir: str) -> str:
        """
        Recompute Merkle root from records file.

        This is useful for double-checking the declared root.

        Args:
            bundle_dir: Path to bundle directory

        Returns:
            Computed Merkle root as hex string
        """
        # Import Merkle tree implementation
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ledger-publisher"))
        from builder.merkle import merkle_root

        # Read and hash all records
        leaves = []
        records_file = Path(bundle_dir) / "records-000.jsonl"

        with open(records_file) as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    # Import canonicalization
                    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ledger-spec"))
                    from reference_impl import deterministic_json_optional

                    canonical = deterministic_json_optional(record)
                    leaf_hash = hashlib.sha256(canonical.encode('utf-8')).hexdigest()
                    leaves.append(leaf_hash)

        # Compute root
        return merkle_root(leaves)
