#!/usr/bin/env python3
"""Upload the archive folders to the Cloudflare R2 bucket.

Files keep the same paths they had under mi.eng.cam.ac.uk/~cipolla/, so a
link only needs its host swapped:

    Publications-Archive/publications/<type>/<file>  ->  publications/<type>/<file>
    Presentations-Archive/<file>                     ->  archive/Presentations/<file>
    Public-Understanding-Archive/<file>              ->  archive/Public-Understanding/<file>
    Cambridge-Server-Copy/<path>                     ->  <path>  (already in server layout)

The R2 keys are read from a file outside the project, never from this script:

    ~/.config/roberto-r2.env   (override with --env-file)

        R2_ACCESS_KEY_ID=...
        R2_SECRET_ACCESS_KEY=...
        R2_ENDPOINT=https://<account-id>.r2.cloudflarestorage.com
        R2_BUCKET=roberto

Usage (from the WebArchives folder):

    tools/.venv/bin/python tools/upload_archive.py --dry-run   # list what would go where
    tools/.venv/bin/python tools/upload_archive.py             # upload

Files already in the bucket with the same size are skipped, so it is safe to
run again after an interruption.
"""
import argparse
import mimetypes
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [
    (ROOT / "Publications-Archive" / "publications", "publications"),
    (ROOT / "Presentations-Archive", "archive/Presentations"),
    (ROOT / "Public-Understanding-Archive", "archive/Public-Understanding"),
    # Files that were only on the Cambridge server, downloaded 2026-12-10 with
    # their server paths kept (publications/..., archive/..., lectures/...).
    (ROOT / "Cambridge-Server-Copy", ""),
]
SKIP_NAMES = {".DS_Store", "Thumbs.db"}
EXTRA_TYPES = {".mp4": "video/mp4", ".mov": "video/quicktime", ".mpeg": "video/mpeg"}


def plan():
    """Yield (local_path, bucket_key) for every file to upload."""
    for folder, prefix in SOURCES:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.name not in SKIP_NAMES and not path.name.startswith("."):
                rel = path.relative_to(folder).as_posix()
                yield path, f"{prefix}/{rel}" if prefix else rel


def content_type(path):
    return EXTRA_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"


def read_env(path):
    values = {}
    for line in Path(path).expanduser().read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    missing = [k for k in ("R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_ENDPOINT", "R2_BUCKET") if not values.get(k)]
    if missing:
        sys.exit(f"{path} is missing: {', '.join(missing)}")
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="list the uploads without connecting to R2")
    parser.add_argument("--env-file", default="~/.config/roberto-r2.env")
    args = parser.parse_args()

    files = list(plan())
    total = sum(p.stat().st_size for p, _ in files)
    print(f"{len(files)} files, {total / 1e9:.2f} GB")

    if args.dry_run:
        for path, key in files:
            print(f"{path.relative_to(ROOT)}  ->  {key}")
        return

    import boto3
    from botocore.config import Config
    from botocore.exceptions import ClientError

    env = read_env(args.env_file)
    s3 = boto3.client(
        "s3",
        endpoint_url=env["R2_ENDPOINT"],
        aws_access_key_id=env["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=env["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
        config=Config(request_checksum_calculation="when_required",
                      response_checksum_validation="when_required"),
    )
    bucket = env["R2_BUCKET"]

    uploaded = skipped = failed = 0
    for i, (path, key) in enumerate(files, 1):
        size = path.stat().st_size
        try:
            if s3.head_object(Bucket=bucket, Key=key)["ContentLength"] == size:
                skipped += 1
                continue
        except ClientError as e:
            if e.response["Error"]["Code"] not in ("404", "NoSuchKey", "NotFound"):
                print(f"[{i}/{len(files)}] FAILED {key}: {e}")
                failed += 1
                continue
        try:
            print(f"[{i}/{len(files)}] {key} ({size / 1e6:.1f} MB)")
            s3.upload_file(str(path), bucket, key, ExtraArgs={"ContentType": content_type(path)})
            uploaded += 1
        except Exception as e:  # keep going; report at the end
            print(f"   FAILED: {e}")
            failed += 1

    print(f"\nDone: {uploaded} uploaded, {skipped} already there, {failed} failed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
