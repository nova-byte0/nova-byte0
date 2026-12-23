"""Adds a bird to birds.toml from an iNaturalist link, and saves the photo.

    python birds/add.py https://www.inaturalist.org/observations/257775413
    python birds/add.py https://www.inaturalist.org/observations/257775413 2

The number at the end picks which photo. Leave it off for the first one.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.inaturalist.org/v1/observations"
# Free to reuse with credit. Skips the non-commercial and no-edits ones.
LICENSES = {"cc0": "CC0 1.0", "cc-by": "CC BY 4.0", "cc-by-sa": "CC BY-SA 4.0"}


def file_name(species: str, ending: str) -> str:
    plain = unicodedata.normalize("NFKD", species).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower().replace("'", "")).strip("-") + ending


def main(link: str, number: int = 1, root: Path = ROOT) -> int:
    found = re.search(r"/observations/(\d+)", link)
    if not found:
        print("Needs a link like https://www.inaturalist.org/observations/257775413")
        return 1
    source = f"https://www.inaturalist.org/observations/{found[1]}"

    with urlopen(f"{API}/{found[1]}", timeout=30) as reply:
        results = json.load(reply)["results"]
    if not results:
        print(f"Nothing at {source}")
        return 1
    seen = results[0]
    if not 1 <= number <= len(seen["photos"]):
        print(f"No photo {number}. That one has {len(seen['photos'])}.")
        return 1
    photo = seen["photos"][number - 1]
    if photo["license_code"] not in LICENSES:
        license_ = photo["license_code"] or "all rights reserved"
        print(f"Can't use that photo, the license is {license_}")
        return 1

    taxon = seen.get("taxon") or {}
    species = taxon.get("preferred_common_name") or taxon.get("name")
    if not species:
        print("Nobody has identified that one yet")
        return 1
    url = photo["url"].partition("?")[0].replace("/square.", "/large.")
    name = file_name(species, Path(url).suffix)
    path = root / "birds/photos" / name
    if path.exists():
        print(f"Already have {name}")
        return 1

    entry = {"species": species, "photo": name,
             "photographer": seen["user"]["name"] or seen["user"]["login"],
             "license": LICENSES[photo["license_code"]], "source": source}
    with urlopen(url, timeout=60) as reply:
        path.write_bytes(reply.read())
    with (root / "birds/birds.toml").open("a", encoding="utf-8", newline="\n") as file:
        file.write("\n[[bird]]\n")
        for field, value in entry.items():
            file.write(f"{field} = {json.dumps(value, ensure_ascii=False)}\n")
    print(f"Added {species}, photo by {entry['photographer']}, {entry['license']}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) == 3 else 1))
