#!/usr/bin/env python3
"""
Build a clean ScummVM freeware-games bundle for the Galaxy Fold APK.

Each game is extracted into its own folder with the game data at the folder
root (or a single nested folder) so ScummVM's recursive auto-detection finds it.

Usage:
  build-games-bundle.py --src-dir DIR --out-dir DIR   # from already-downloaded zips
  build-games-bundle.py --out-dir DIR                 # downloads from the manifest

The manifest below is the single source of truth. Only games officially
released as freeware by their copyright holders are listed (ScummVM wiki
"Freeware Games" + developer sites).
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

# (zip_filename, target_folder_name, source_url)
# mode is inferred: single-top-folder zips are flattened; root-file zips keep root.
MANIFEST = [
    ("bass-cd-1.2.zip",            "Beneath a Steel Sky",
     "https://downloads.scummvm.org/frs/extras/Beneath%20a%20Steel%20Sky/bass-cd-1.2.zip"),
    ("FOTAQ_Talkie-original.zip",  "Flight of the Amazon Queen",
     "https://downloads.scummvm.org/frs/extras/Flight%20of%20the%20Amazon%20Queen/FOTAQ_Talkie-original.zip"),
    ("lure-1.1.zip",               "Lure of the Temptress",
     "https://downloads.scummvm.org/frs/extras/Lure%20of%20the%20Temptress/lure-1.1.zip"),
    ("drascula-1.0.zip",           "Drascula - The Vampire Strikes Back",
     "https://downloads.scummvm.org/frs/extras/Drascula_%20The%20Vampire%20Strikes%20Back/drascula-1.0.zip"),
    ("drascula-audio-2.0.zip",     "Drascula - The Vampire Strikes Back",  # merged (music addon)
     "https://downloads.scummvm.org/frs/extras/Drascula_%20The%20Vampire%20Strikes%20Back/drascula-audio-2.0.zip"),
    ("dreamweb-uk-1.1.zip",        "Dreamweb",
     "https://downloads.scummvm.org/frs/extras/Dreamweb/dreamweb-uk-1.1.zip"),
    ("gotfree.zip",                "God of Thunder",
     "https://downloads.scummvm.org/frs/extras/God%20of%20Thunder/gotfree.zip"),
    ("griffon-1.0.zip",            "Griffon Legend",
     "https://downloads.scummvm.org/frs/extras/Griffon%20Legend/griffon-1.0.zip"),
    # NOTE: Mystery House (MYSTHOUS.zip) intentionally omitted: it ships as an
    # Apple II .DSK disk image whose MD5/size/filename match none of the ADL
    # engine's detection entries (gameDiskDescriptions expects mysthous.dsk @
    # 116480 bytes), so it would not auto-detect on Android's case-sensitive
    # filesystem. Re-add only with a matching extracted 'mysthous' data file.
    ("nippon-1.0.zip",             "Nippon Safes (DOS)",
     "https://downloads.scummvm.org/frs/extras/Nippon%20Safes/nippon-1.0.zip"),
    ("nippon-amiga-1.0.zip",       "Nippon Safes (Amiga)",
     "https://downloads.scummvm.org/frs/extras/Nippon%20Safes/nippon-amiga-1.0.zip"),
    ("sfinx-en-v1.1.zip",          "Sfinx",
     "https://downloads.scummvm.org/frs/extras/Sfinx/sfinx-en-v1.1.zip"),
    ("soltys-en-v1.0.zip",         "Soltys",
     "https://downloads.scummvm.org/frs/extras/Soltys/soltys-en-v1.0.zip"),
    # SLUDGE engine games
    ("atw.zip",                    "Above The Waves",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/atw.zip"),
    ("cubert-1.25.zip",            "Cubert Badbone",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/cubert-1.25.zip"),
    ("frasse-1.04.zip",            "Frasse and the Peas of Kejick",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/frasse-1.04.zip"),
    ("fullmoon.zip",               "Full Moon",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/fullmoon.zip"),
    ("interview.zip",              "The Interview",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/interview.zip"),
    ("leptonsquest.zip",           "Lepton's Quest",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/leptonsquest.zip"),
    ("mandy-1.4.zip",              "Mandy Christmas Adventure",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/mandy-1.4.zip"),
    ("nsc.zip",                    "Nathan's Second Chance",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/nsc.zip"),
    ("ooo.zip",                    "Out Of Order",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/ooo.zip"),
    ("robinsrescue.zip",           "Robin's Rescue",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/robinsrescue.zip"),
    ("samnmaxfl.zip",              "Sam and Max Flintlocked",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/samnmaxfl.zip"),
    ("tgttpoacs.zip",              "The Game That Takes Place On a Cruise Ship",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/tgttpoacs.zip"),
    ("tsotc-v6.zip",               "The Secret of Tremendous Corporation",
     "https://downloads.scummvm.org/frs/extras/SLUDGE/tsotc-v6.zip"),
    # WAGE collection (multiple games, structure preserved)
    ("wage-games-master-1.0.zip",  "WAGE Collection",
     "https://downloads.scummvm.org/frs/extras/WAGE/wage-games-master-1.0.zip"),
    # Bonus: Hugo's House of Horrors (archive.org)
    ("hugo1.zip",                  "Hugo's House of Horrors",
     "https://archive.org/download/hugos_house_of_horrors_12s/hugo1.zip"),
]

# Games whose music/addon must be merged into an existing game folder.
# (addon_zip, target_folder, subpath_to_flatten)
AUDIO_MERGE = {
    "drascula-audio-2.0.zip": ("Drascula - The Vampire Strikes Back", "audio"),
}


def download(url, dest):
    for attempt in range(3):
        r = subprocess.run(["curl", "-sSL", "--fail", "--retry", "2", "--retry-delay", "3",
                            "-o", dest, url], capture_output=True, timeout=600)
        if r.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 0:
            return True
    return False


def extract_with_mode(zip_path, dest_root):
    """Extract a zip, flattening a single top-level folder if present.
    Returns the game-root path inside dest_root."""
    with zipfile.ZipFile(zip_path) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/") and n.strip()]
        if not names:
            return None
        top_dirs = set()
        root_files = []
        for n in names:
            parts = n.split("/")
            if len(parts) > 1:
                top_dirs.add(parts[0])
            else:
                root_files.append(n)
        zf.extractall(dest_root)

    # Single top-level directory and no root files -> flatten it
    if len(top_dirs) == 1 and not root_files:
        sub = os.path.join(dest_root, list(top_dirs)[0])
        if os.path.isdir(sub):
            return sub
    return dest_root


def build(src_dir, out_dir):
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    games_dir = os.path.join(out_dir, "games")
    os.makedirs(games_dir, exist_ok=True)

    built = []
    failed = []
    seen_folders = {}

    for zip_name, folder_name, url in MANIFEST:
        # Skip the audio addon here; it is merged separately.
        if zip_name in AUDIO_MERGE:
            continue
        zip_path = os.path.join(src_dir, zip_name) if src_dir else None
        if not zip_path or not os.path.exists(zip_path):
            # download
            cache = os.path.join(out_dir, "_zips")
            os.makedirs(cache, exist_ok=True)
            zip_path = os.path.join(cache, zip_name)
            if not os.path.exists(zip_path):
                print(f"  downloading {zip_name} ...", flush=True)
                if not download(url, zip_path):
                    failed.append((zip_name, "download failed"))
                    continue

        target = os.path.join(games_dir, folder_name)
        os.makedirs(target, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            root = extract_with_mode(zip_path, tmp)
            if root is None:
                failed.append((zip_name, "empty zip"))
                continue
            # Move contents of root into target
            for entry in os.listdir(root):
                s = os.path.join(root, entry)
                d = os.path.join(target, entry)
                if os.path.exists(d):
                    if os.path.isdir(d):
                        shutil.rmtree(d)
                    else:
                        os.remove(d)
                shutil.move(s, d)
        built.append(folder_name)
        print(f"  OK  {folder_name}")

    # Merge audio addons (flatten subpath into target root)
    for zip_name, (folder_name, subpath) in AUDIO_MERGE.items():
        zip_path = os.path.join(src_dir, zip_name) if src_dir else None
        if not zip_path or not os.path.exists(zip_path):
            cache = os.path.join(out_dir, "_zips")
            os.makedirs(cache, exist_ok=True)
            zip_path = os.path.join(cache, zip_name)
            if not os.path.exists(zip_path):
                url = next(u for z, _, u in MANIFEST if z == zip_name)
                if not download(url, zip_path):
                    failed.append((zip_name, "download failed"))
                    continue
        target = os.path.join(games_dir, folder_name)
        if not os.path.isdir(target):
            failed.append((zip_name, f"target missing: {folder_name}"))
            continue
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(tmp)
            audio_src = os.path.join(tmp, subpath)
            if os.path.isdir(audio_src):
                for entry in os.listdir(audio_src):
                    s = os.path.join(audio_src, entry)
                    d = os.path.join(target, entry)
                    if os.path.exists(d):
                        os.remove(d) if os.path.isfile(d) else shutil.rmtree(d)
                    shutil.move(s, d)
                # keep the addon readme/license alongside
                for extra in ("readme.txt", "changelog"):
                    p = os.path.join(tmp, extra)
                    if os.path.isfile(p):
                        shutil.copy(p, os.path.join(target, f"music-addon-{extra}"))
        built.append(folder_name + " (+music)")
        print(f"  OK  {folder_name} (+music merged)")

    # clean up downloaded zips cache
    cache = os.path.join(out_dir, "_zips")
    if os.path.isdir(cache):
        shutil.rmtree(cache)

    return built, failed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-dir", help="directory with already-downloaded zips")
    ap.add_argument("--out-dir", required=True, help="output bundle directory")
    args = ap.parse_args()

    print(f"Building games bundle -> {args.out_dir}")
    built, failed = build(args.src_dir, args.out_dir)
    print(f"\nBuilt {len(built)} entries, {len(failed)} failed")
    for z, why in failed:
        print(f"  FAILED {z}: {why}")
    # total size
    total = 0
    for root, _, files in os.walk(args.out_dir):
        for f in files:
            total += os.path.getsize(os.path.join(root, f))
    print(f"Total size: {total/1024/1024:.0f} MiB")
    # Robustness for CI: a single flaky download must not break the APK build.
    # Fail only if nothing at all could be bundled.
    games_dir = os.path.join(args.out_dir, "games")
    have_games = os.path.isdir(games_dir) and any(
        os.path.isdir(os.path.join(games_dir, d)) for d in os.listdir(games_dir))
    if not have_games:
        print("ERROR: no games could be bundled")
        sys.exit(1)
    if failed:
        print(f"WARNING: {len(failed)} game(s) failed to download; bundling the rest")
    sys.exit(0)


if __name__ == "__main__":
    main()