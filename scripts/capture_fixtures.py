"""Capture a small, trimmed snapshot of the live Game Pass catalog as test fixtures.

Run it when Microsoft changes the response format, then re-run the tests:

    python -I scripts/capture_fixtures.py tests/fixtures

It keeps only a handful of products per list, and drops long texts (descriptions,
legal labels, screenshots) so the fixtures stay small and contain no prose.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

MARKET = "DE"
LANGUAGE = "de-DE"
PER_LIST = {"catalog": 12, "new": 8, "coming": 6, "leaving": 3, "popular": 5}

LISTS = {
    "console": {
        "catalog": "f6f1f99f-9b49-4ccd-b3bf-4d9767a77f5e",
        "new": "f13cf6b4-57e6-4459-89df-6aec18cf0538",
        "coming": "095bda36-f5cd-43f2-9ee1-0a72f371fb96",
        "leaving": "393f05bf-e596-4ef6-9487-6d4fa0eab987",
        "popular": "eab7757c-ff70-45af-bfa6-79d3cfb2bf81",
    },
    "pc": {
        "catalog": "fdd9e2a7-0fee-49f6-ad69-4354098401ff",
        "new": "163cdff5-442e-4957-97f5-1050a3546511",
        "coming": "4165f752-d702-49c8-886b-fb57936f6bae",
        "leaving": "cc7fc951-d00f-410e-9e02-5e4628e04163",
        "popular": "a884932a-f02b-40c8-a903-a008c23b1df1",
    },
    "ea_play": {"catalog": "b8900d09-a491-44cc-916e-32b5acae621b"},
}

KEEP_REMOTE = {
    "StoreId",
    "ProductTitle",
    "DeveloperName",
    "PublisherName",
    "Image_Tile",
    "Image_Poster",
    "Image_Hero",
    "Image_TitledHero",
    "Categories",
    "LocalizedCategories",
    "OriginalReleaseDate",
    "AnonymousPrice",
    "XboxTitleId",
    "XCloudTitleId",
    "PassMetadataByPassProductId",
    "AvailablePlatforms",
}
KEEP_MOBILE = {
    "StoreId",
    "ProductTitle",
    "ProductType",
    "ReviewScore",
    "ReviewCount",
    "ApproximateSizeInBytes",
    "ConsoleComingSoonDate",
    "IsEAPlay",
    "AllowedPlatforms",
    "XboxConsoleGenCompatible",
    "ImageTile",
    "ImagePoster",
    "ImageHero",
    "Categories",
    "ContentRating",
    "OriginalReleaseDate",
}


def _get(url: str):
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def _post(url: str, body: dict):
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.load(response)


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    sigls: dict[str, list] = {}
    wanted: set[str] = set()
    for lists in LISTS.values():
        for kind, sigl_id in lists.items():
            data = _get(
                "https://catalog.gamepass.com/sigls/v2"
                f"?id={sigl_id}&language={LANGUAGE.lower()}&market={MARKET}"
            )
            head, entries = data[0], [e for e in data[1:] if "id" in e]
            keep = entries[: PER_LIST[kind]]
            sigls[sigl_id] = [head, *keep]
            wanted.update(e["id"] for e in keep)
    # The catalog lists must contain every product of the other lists of their platform.
    for lists in LISTS.values():
        catalog = sigls[lists["catalog"]]
        known = {e["id"] for e in catalog[1:]}
        for sigl_id in lists.values():
            for entry in sigls[sigl_id][1:]:
                if entry["id"] not in known:
                    catalog.append({"id": entry["id"]})
                    known.add(entry["id"])

    ids = sorted(wanted)
    remote = _post(
        "https://catalog.gamepass.com/products"
        f"?market={MARKET}&language={LANGUAGE}&hydration=RemoteHighSapphire0",
        {"Products": ids},
    )["Products"]
    mobile = _post(
        "https://catalog.gamepass.com/products"
        f"?market={MARKET}&language={LANGUAGE}&hydration=MobileDetailsForConsole",
        {"Products": ids},
    )["Products"]

    def trim(products: dict, keep: set[str]) -> dict:
        return {pid: {k: v for k, v in p.items() if k in keep} for pid, p in products.items()}

    (out_dir / "sigls.json").write_text(json.dumps(sigls, indent=1, ensure_ascii=False), "utf-8")
    (out_dir / "products_remote.json").write_text(
        json.dumps({"Products": trim(remote, KEEP_REMOTE)}, indent=1, ensure_ascii=False), "utf-8"
    )
    (out_dir / "products_mobile.json").write_text(
        json.dumps({"Products": trim(mobile, KEEP_MOBILE)}, indent=1, ensure_ascii=False), "utf-8"
    )
    print(f"{len(sigls)} lists, {len(ids)} products -> {out_dir}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "tests/fixtures"))
