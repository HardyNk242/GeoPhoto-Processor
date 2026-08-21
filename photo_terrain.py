#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
photo_terrain.py - Batch processing of geology field photos.

For each photo in a folder this tool:
  1. creates a lighter copy (resized + recompressed) in an output folder;
  2. renames the copy   NH_<locality>_<original camera number>.jpg ;
  3. burns the copyright  © Nkodia_Hardy @UMNG  onto the image;
  4. keeps the EXIF metadata (date, GPS, camera) and writes the
     Artist / Copyright / Software fields;
  5. logs the old-name -> new-name mapping to a CSV file.

The originals are NEVER modified or moved.

Minimal usage (from the folder that holds the photos):
    python photo_terrain.py --locality Mfilou

Examples:
    python photo_terrain.py -l Kinkala --max-size 1600 --quality 80
    python photo_terrain.py -l Loufoulakari --position bottom-left --recursive
    python photo_terrain.py -l Test --dry-run
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:
    sys.exit("Pillow is not installed.  ->  pip install Pillow")

# Optional .heic (iPhone) support:  pip install pillow-heif
try:
    import pillow_heif  # type: ignore

    pillow_heif.register_heif_opener()
    HEIC_OK = True
except Exception:
    HEIC_OK = False

try:  # so the (c) symbol prints correctly in the Windows console
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".heic", ".heif"}

PREFIXE_DEFAUT = "NH"
COPYRIGHT_DEFAUT = "© Nkodia_Hardy @UMNG"
ARTIST_EXIF = "Nkodia Hardy"

# EXIF tags (IFD0)
EXIF_ARTIST = 0x013B
EXIF_COPYRIGHT = 0x8298
EXIF_ORIENTATION = 0x0112
EXIF_SOFTWARE = 0x0131
EXIF_DESCRIPTION = 0x010E
# Windows "XP" fields (UTF-16, shown in Properties > Details)
EXIF_XP_AUTHOR = 0x9C9D
EXIF_XP_COMMENT = 0x9C9C
EXIF_XP_SUBJECT = 0x9C9F

APP_NOM = "GeoPhoto Processor"
APP_VERSION = "1.0"
INSTITUTION = "Marien Ngouabi University (UMNG)"

POLICES = [  # the first one found is used
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
def sans_accents(txt: str) -> str:
    """Strip accents and replace every char outside [A-Za-z0-9] with '-'."""
    txt = unicodedata.normalize("NFKD", txt)
    txt = "".join(c for c in txt if not unicodedata.combining(c))
    txt = re.sub(r"[^A-Za-z0-9]+", "-", txt).strip("-")
    return txt


def texte_exif(txt: str) -> str:
    """Standard EXIF fields are ASCII: the (c) symbol would be lost there."""
    return txt.replace("©", "(c)").encode("ascii", "replace").decode("ascii")


def texte_xp(txt: str) -> bytes:
    """Windows XP fields: UTF-16 little-endian, null-terminated."""
    return txt.encode("utf-16-le") + bytes(2)


EXIF_GPS_IFD = 0x8825


def _to_degrees(valeur) -> float:
    """Convert an EXIF (deg, min, sec) triple into decimal degrees."""
    d, m, s = (float(x) for x in valeur)
    return d + m / 60.0 + s / 3600.0


def lire_gps(path: Path) -> tuple[float | None, float | None]:
    """
    Read the GPS coordinates stored by the camera/phone in the EXIF data.
    Returns (latitude, longitude) in decimal degrees, or (None, None)
    if the photo carries no position.
    """
    try:
        with Image.open(path) as im:
            gps = im.getexif().get_ifd(EXIF_GPS_IFD)
    except Exception:
        return (None, None)
    if not gps or 2 not in gps or 4 not in gps:
        return (None, None)
    try:
        lat = _to_degrees(gps[2])
        lon = _to_degrees(gps[4])
        ref_lat = gps.get(1, "N")
        ref_lon = gps.get(3, "E")
        if isinstance(ref_lat, bytes):
            ref_lat = ref_lat.decode(errors="ignore")
        if isinstance(ref_lon, bytes):
            ref_lon = ref_lon.decode(errors="ignore")
        if str(ref_lat).upper().startswith("S"):
            lat = -lat
        if str(ref_lon).upper().startswith("W"):
            lon = -lon
        return (round(lat, 6), round(lon, 6))
    except Exception:
        return (None, None)


def numero_photo(stem: str) -> str:
    """
    Recover the number assigned by the camera.
    IMG_2345      -> 2345
    DSC_0123      -> 0123
    P1010045      -> 1010045
    20240513_1425 -> 1425   (last group of digits)
    """
    groupes = re.findall(r"\d+", stem)
    if groupes:
        return groupes[-1]
    return sans_accents(stem) or "nonum"


def charger_police(taille: int):
    for chemin in POLICES:
        if os.path.exists(chemin):
            try:
                return ImageFont.truetype(chemin, taille)
            except Exception:
                continue
    try:  # default font, scaled (Pillow >= 9.2)
        return ImageFont.load_default(size=taille)
    except TypeError:
        return ImageFont.load_default()


PREFIXE_SORTIE = "Processed_"


def deja_traite(chemin: Path) -> bool:
    """True if the file already sits inside an output folder we produced."""
    return any(d.name.startswith(PREFIXE_SORTIE) for d in chemin.parents)


def lister_photos(source: Path, recursif: bool, dossier_sortie: Path) -> list[Path]:
    motif = "**/*" if recursif else "*"
    return [
        p
        for p in sorted(source.glob(motif))
        if p.is_file()
        and p.suffix.lower() in EXTENSIONS
        and dossier_sortie not in p.parents
        and p.parent != dossier_sortie
        and not deja_traite(p)
    ]


# --------------------------------------------------------------------------- #
#  Image processing
# --------------------------------------------------------------------------- #
def redimensionner(img: Image.Image, max_cote: int) -> Image.Image:
    if max_cote <= 0:
        return img
    largeur, hauteur = img.size
    if max(largeur, hauteur) <= max_cote:
        return img
    facteur = max_cote / float(max(largeur, hauteur))
    return img.resize(
        (max(1, round(largeur * facteur)), max(1, round(hauteur * facteur))),
        Image.LANCZOS,
    )


def incruster_copyright(
    img: Image.Image,
    texte: str,
    position: str,
    ratio_police: float,
    opacite: int,
) -> Image.Image:
    """Draw the text on a translucent band, with a drop shadow."""
    largeur, hauteur = img.size
    taille = max(12, int(largeur * ratio_police))
    police = charger_police(taille)

    calque = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dessin = ImageDraw.Draw(calque)

    x0, y0, x1, y1 = dessin.textbbox((0, 0), texte, font=police)
    tw, th = x1 - x0, y1 - y0
    marge = max(8, int(largeur * 0.012))
    pad = max(4, int(taille * 0.30))

    if position.endswith("right"):
        x = largeur - tw - marge - pad
    elif position.endswith("center"):
        x = (largeur - tw) // 2
    else:  # left
        x = marge + pad
    y = marge + pad if position.startswith("top") else hauteur - th - marge - pad

    # dark translucent band behind the text (readable on a bright outcrop)
    dessin.rounded_rectangle(
        [x - pad, y - pad, x + tw + pad, y + th + pad],
        radius=max(3, pad // 2),
        fill=(0, 0, 0, int(opacite * 0.45)),
    )
    # drop shadow then the text
    decal = max(1, taille // 18)
    dessin.text((x - x0 + decal, y - y0 + decal), texte, font=police, fill=(0, 0, 0, opacite))
    dessin.text((x - x0, y - y0), texte, font=police, fill=(255, 255, 255, opacite))

    return Image.alpha_composite(img.convert("RGBA"), calque).convert("RGB")


def traiter(src: Path, dst: Path, args: argparse.Namespace) -> tuple[int, int]:
    """Return (original_size, copy_size) in bytes."""
    poids_avant = src.stat().st_size

    with Image.open(src) as brut:
        exif = brut.getexif()
        img = ImageOps.exif_transpose(brut)  # apply the EXIF rotation
        img = img.convert("RGB")
        img = redimensionner(img, args.max_size)
        if not args.no_watermark:
            img = incruster_copyright(
                img, args.copyright, args.position, args.font_ratio, args.opacity
            )

        # EXIF: keep everything (incl. GPS), reset orientation (already applied)
        exif[EXIF_ORIENTATION] = 1
        exif[EXIF_ARTIST] = texte_exif(args.artist)
        exif[EXIF_COPYRIGHT] = texte_exif(args.copyright)
        exif[EXIF_SOFTWARE] = texte_exif(f"{APP_NOM} {APP_VERSION} - {INSTITUTION}")
        exif[EXIF_XP_AUTHOR] = texte_xp(args.artist)
        exif[EXIF_XP_COMMENT] = texte_xp(args.copyright)  # keeps the real (c) symbol
        if getattr(args, "locality", None):
            exif[EXIF_DESCRIPTION] = texte_exif(f"Locality: {args.locality}")
            exif[EXIF_XP_SUBJECT] = texte_xp(f"Locality: {args.locality}")

        dst.parent.mkdir(parents=True, exist_ok=True)
        img.save(
            dst,
            format="JPEG",
            quality=args.quality,
            optimize=True,
            progressive=True,
            subsampling="4:2:0",
            exif=exif.tobytes(),
        )

    # keep the original file date
    st = src.stat()
    os.utime(dst, (st.st_atime, st.st_mtime))
    return poids_avant, dst.stat().st_size


# --------------------------------------------------------------------------- #
#  Main program
# --------------------------------------------------------------------------- #
def analyser_arguments() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Lighter, renamed and signed copies of geology field photos.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example:  python photo_terrain.py -l Kinkala --max-size 1600",
    )
    p.add_argument("-l", "--locality", default=None,
                   help="Locality name (e.g. Kinkala). If omitted, you are prompted.")
    p.add_argument("-s", "--source", default=".", help="Photo folder (default: current folder)")
    p.add_argument("-o", "--output", default=None,
                   help="Output folder (default: <source>/Processed_<locality>)")
    p.add_argument("-p", "--prefix", default=PREFIXE_DEFAUT,
                   help="Name prefix / zone code (default: " + PREFIXE_DEFAUT + ")")
    p.add_argument("--max-size", type=int, default=2000,
                   help="Max size of the longest side in pixels, 0 = no resizing (default: 2000)")
    p.add_argument("-q", "--quality", type=int, default=85, help="JPEG quality 1-95 (default: 85)")
    p.add_argument("-c", "--copyright", default=COPYRIGHT_DEFAUT,
                   help="Copyright text (default: " + COPYRIGHT_DEFAUT + ")")
    p.add_argument("--artist", default=ARTIST_EXIF, help="EXIF Artist field")
    p.add_argument("--position", default="bottom-right",
                   choices=["bottom-right", "bottom-left", "bottom-center",
                            "top-right", "top-left", "top-center"],
                   help="Copyright position (default: bottom-right)")
    p.add_argument("--font-ratio", type=float, default=0.015,
                   help="Text size as a fraction of the width (default: 0.015)")
    p.add_argument("--opacity", type=int, default=200, help="Text opacity 0-255 (default: 200)")
    p.add_argument("--no-watermark", action="store_true", help="Do not burn the copyright")
    p.add_argument("-r", "--recursive", action="store_true", help="Include sub-folders")
    p.add_argument("--overwrite", action="store_true", help="Overwrite copies already present")
    p.add_argument("--dry-run", action="store_true", help="Simulation: print without writing")
    return p.parse_args()


def demander(question: str, defaut: str = "") -> str:
    """Small keyboard prompt, for double-click use on Windows."""
    invite = question + (" [" + defaut + "]: " if defaut else ": ")
    try:
        rep = input(invite).strip()
    except EOFError:
        rep = ""
    return rep or defaut


def main() -> int:
    args = analyser_arguments()
    args.quality = max(1, min(95, args.quality))
    args.opacity = max(0, min(255, args.opacity))

    # Interactive mode: nothing on the command line -> ask on screen
    interactif = args.locality is None
    if interactif:
        print("=" * 70)
        print("  GeoPhoto Processor - field photo batch - " + COPYRIGHT_DEFAUT)
        print("=" * 70)
        args.prefix = demander("Zone code", args.prefix)
        while not args.locality:
            args.locality = demander("Locality name (e.g. Ngongo)")
            if not args.locality:
                print("  -> locality is required.")
        print()

    source = Path(args.source).expanduser().resolve()
    if not source.is_dir():
        print("[ERROR] Folder not found: " + str(source))
        return 1

    locality = sans_accents(args.locality)
    if not locality:
        print("[ERROR] Invalid locality name.")
        return 1
    prefixe = sans_accents(args.prefix) or PREFIXE_DEFAUT

    sortie = (Path(args.output).expanduser().resolve() if args.output
              else source / (PREFIXE_SORTIE + locality))

    photos = lister_photos(source, args.recursive, sortie)
    if not photos:
        print("[INFO] No photo found in: " + str(source))
        if not HEIC_OK:
            print("       (.heic files? install  pip install pillow-heif)")
        return 0

    print("Source    : " + str(source))
    print("Output    : " + str(sortie))
    print("Locality  : " + locality)
    print("Copyright : " + args.copyright)
    print("Photos    : " + str(len(photos)))
    if args.max_size:
        print(f"Reduction : max side {args.max_size} px, quality {args.quality}")
    else:
        print(f"Reduction : recompress only, quality {args.quality}")
    if args.dry_run:
        print(">>> SIMULATION MODE: no file will be written.")
    print("-" * 70)

    noms_pris: set[str] = set()
    lignes_csv: list[dict] = []
    ok = ignores = erreurs = doublons = 0
    total_avant = total_apres = 0

    for i, src in enumerate(photos, 1):
        numero = numero_photo(src.stem)
        base = f"{prefixe}_{locality}_{numero}"
        nom = base + ".jpg"
        suffixe = 2
        doublon = False
        while nom.lower() in noms_pris:  # two photos sharing the same number
            nom = f"{base}-{suffixe}.jpg"
            suffixe += 1
            doublon = True
        noms_pris.add(nom.lower())
        if doublon:
            print(f"  [!] Duplicate number: {base}.jpg already taken, "
                  f"{src.name} becomes {nom} (no file overwritten).")
            doublons += 1

        dst = sortie / nom
        etiquette = f"[{i}/{len(photos)}] {src.name} -> {nom}"

        if dst.exists() and not args.overwrite and not args.dry_run:
            print(etiquette + "  (already exists, skipped)")
            ignores += 1
            continue

        if args.dry_run:
            print(etiquette)
            ok += 1
            continue

        try:
            avant, apres = traiter(src, dst, args)
            total_avant += avant
            total_apres += apres
            gain = 100 * (1 - apres / avant) if avant else 0
            print(f"{etiquette}  {avant/1e6:.1f} MB -> {apres/1e6:.1f} MB  ({-gain:+.0f} %)")
            lat, lon = lire_gps(src)
            lignes_csv.append(
                {
                    "new_name": nom,
                    "original_name": src.name,
                    "original_path": str(src),
                    "locality": locality,
                    "number": numero,
                    "latitude": "" if lat is None else lat,
                    "longitude": "" if lon is None else lon,
                    "original_size_MB": round(avant / 1e6, 2),
                    "output_size_MB": round(apres / 1e6, 2),
                }
            )
            ok += 1
        except Exception as e:
            print(f"{etiquette}  [FAILED] {e}")
            erreurs += 1

    print("-" * 70)
    print(f"Processed : {ok}   Skipped : {ignores}   Renamed duplicates : {doublons}   Errors : {erreurs}")
    if total_avant:
        print(f"Size      : {total_avant/1e6:.1f} MB -> {total_apres/1e6:.1f} MB "
              f"({100*(total_apres/total_avant-1):+.0f} %)")

    if lignes_csv:
        horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = sortie / f"inventory_{locality}_{horodatage}.csv"
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(lignes_csv[0].keys()), delimiter=";")
            w.writeheader()
            w.writerows(lignes_csv)
        print("Inventory : " + str(csv_path))

    if interactif:
        print()
        demander("Done. Press Enter to close")

    return 0 if erreurs == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
