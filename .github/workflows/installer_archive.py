#!/usr/bin/env python3
"""Create and unpack AES-encrypted ZIP archives for installer artifacts."""

import argparse
import os
from pathlib import Path
import zipfile

import pyzipper


def password_bytes() -> bytes:
    value = os.environ.get("ZIP_PASSWORD", "")
    if not value:
        raise SystemExit("ZIP_PASSWORD must be set")
    return value.encode("utf-8")


def protect(source: Path, destination: Path) -> None:
    with pyzipper.AESZipFile(
        destination,
        "w",
        compression=zipfile.ZIP_DEFLATED,
        encryption=pyzipper.WZ_AES,
    ) as archive:
        archive.setpassword(password_bytes())
        archive.write(source, arcname=source.name)


def extract(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with pyzipper.AESZipFile(source) as archive:
        archive.setpassword(password_bytes())
        for member in archive.infolist():
            if Path(member.filename).name != member.filename:
                raise SystemExit(f"Unexpected path in installer archive: {member.filename}")
            archive.extract(member, destination)


def create_archive(destination: Path, sources: list[Path], encrypted: bool) -> None:
    archive_type = pyzipper.AESZipFile if encrypted else zipfile.ZipFile
    options = {"compression": zipfile.ZIP_DEFLATED}
    if encrypted:
        options["encryption"] = pyzipper.WZ_AES

    with archive_type(destination, "w", **options) as archive:
        if encrypted:
            archive.setpassword(password_bytes())
        for source in sources:
            if not source.is_file():
                raise SystemExit(f"Missing installer archive input: {source}")
            archive.write(source, arcname=source.name)


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)

    protect_parser = commands.add_parser("protect")
    protect_parser.add_argument("source", type=Path)
    protect_parser.add_argument("destination", type=Path)

    extract_parser = commands.add_parser("extract")
    extract_parser.add_argument("source", type=Path)
    extract_parser.add_argument("destination", type=Path)

    archive_parser = commands.add_parser("archive")
    archive_parser.add_argument("--encrypted", action="store_true")
    archive_parser.add_argument("destination", type=Path)
    archive_parser.add_argument("sources", nargs="+", type=Path)

    args = parser.parse_args()
    if args.command == "protect":
        protect(args.source, args.destination)
    elif args.command == "extract":
        extract(args.source, args.destination)
    else:
        create_archive(args.destination, args.sources, args.encrypted)


if __name__ == "__main__":
    main()
