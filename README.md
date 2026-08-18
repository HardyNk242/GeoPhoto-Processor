# GeoPhoto Processor

Batch tool for geology field photos: makes lighter copies, renames them from the
camera number, burns a copyright watermark, preserves EXIF/GPS metadata, and
writes a CSV inventory (with GPS coordinates ready for QGIS).

**Author:** Nkodia Hardy — Marien Ngouabi University (UMNG)
**Originals are never modified or moved.**

---

# English

## What it does

For every photo in a folder, it creates a copy that is:

1. **Lighter** — resized (default: longest side 2000 px) and recompressed (JPEG quality 85).
2. **Renamed** — `NH_<locality>_<camera number>.jpg`, e.g. `DSC_0042.JPG → NH_Ngongo_0042.jpg`.
   The number is the one the camera assigned; nothing is renumbered arbitrarily.
3. **Signed** — a `© Nkodia_Hardy @UMNG` watermark is drawn on the image.
4. **Traceable** — EXIF is preserved (date, camera and **GPS**), and the Artist,
   Copyright and Software fields are filled in.
5. **Logged** — an `inventory_<locality>_<date>.csv` records the old→new mapping
   and the GPS coordinates.

## Requirements

- **Windows** (tested on Windows 11).
- **Python 3.9+** — installed once from [python.org](https://python.org)
  (tick *"tcl/tk and IDLE"* and *"Add python.exe to PATH"*), or Anaconda.
- **Pillow** — you do **not** need to install it by hand. On the first launch the
  app installs it for you automatically (an internet connection is needed that
  one time).
- *Optional:* to process iPhone `.heic` files:
  ```bash
  pip install pillow-heif
  ```

## Files (keep them together in one folder)

| File | Role |
|------|------|
| `GeoPhotoProcessor.pyw` | The application (graphical interface) |
| `photo_terrain.py` | The processing engine (also usable from the command line) |
| `bootstrap.py` | First-run setup: checks and installs the requirements |
| `Launch_GeoPhotoProcessor.bat` | Double-click launcher for Windows |
| `README.md` | This document |

## Two ways to run

### A) Standalone app — no Python needed (recommended)

Download **`GeoPhotoProcessor.exe`** from the
[**Releases**](https://github.com/HardyNk242/GeoPhoto-Processor/releases) page and
double-click it. Python is embedded inside the executable — nothing to install.

- The first launch takes a few seconds (the app unpacks itself once).
- Windows SmartScreen may show *"Windows protected your PC"* because the file is
  not code-signed. Click **More info → Run anyway**. This is normal for a small
  independent tool.

### B) From the Python source

Double-click **`Launch_GeoPhotoProcessor.bat`**.

- **First run:** a small console window checks the requirements and, if Pillow is
  missing, downloads and installs it for you — then the app opens by itself.
- **Every run after that:** the app opens directly, with no console.

For quick access: right-click the `.bat` → **Send to → Desktop (create shortcut)**.

## Building the .exe yourself

Run **`build_exe.bat`** (uses PyInstaller). Build with a **python.org** CPython,
not Anaconda — Anaconda's tkinter does not bundle correctly. The result is
`dist\GeoPhotoProcessor.exe`.

## Using the app

1. **Photo folder** — click *Select…* and choose the folder of photos.
   The number of photos and their total size appear below.
2. **Identification** — enter the **Zone code** (e.g. `NH`) and the **Locality**
   (e.g. `Ngongo`). The blue/orange tags and the rename preview update live.
3. **Image settings** — set JPEG quality, max side (0 = keep original size),
   and the watermark corner (2×2 grid).
4. **Options** — toggle resize, watermark, CSV inventory, sub-folders, and
   *Simulation* (a dry run that writes nothing — good for a first check).
5. Click **START PROCESSING**. The progress bar shows `% (done/total)` and the
   log lists each file. Results go to a new `Processed_<locality>` sub-folder.

## Command line (optional, for large batches)

Run from inside the photo folder:

```bash
python photo_terrain.py --locality Ngongo
```

Preview first, writing nothing:

```bash
python photo_terrain.py --locality Ngongo --dry-run
```

| Option | Effect |
|--------|--------|
| `-l`, `--locality` | Locality name (required) |
| `-p`, `--prefix` | Zone code / name prefix (default `NH`) |
| `--max-size` | Max longest side in px, `0` = no resize (default `2000`) |
| `-q`, `--quality` | JPEG quality 1–95 (default `85`) |
| `-c`, `--copyright` | Watermark text |
| `--position` | `bottom-right`, `bottom-left`, `top-right`, `top-left`, … |
| `--no-watermark` | Do not burn the copyright |
| `-r`, `--recursive` | Include sub-folders |
| `--dry-run` | Simulation: print without writing |

## Output

- A sub-folder **`Processed_<locality>`** next to your photos.
- Renamed, lighter, watermarked JPEG copies.
- A CSV inventory with these columns:
  `new_name ; original_name ; original_path ; locality ; number ;
  latitude ; longitude ; original_size_MB ; output_size_MB`

**QGIS tip:** the CSV holds each photo's `latitude`/`longitude`, so you can add it
in QGIS via *Layer → Add Delimited Text Layer* (X = longitude, Y = latitude) and
every photo becomes a point on your map — no manual entry. Coordinates are read
from the photo EXIF; the columns stay empty for photos taken without GPS.

## Good to know

- **Originals are never touched** — only copies are written.
- **No file is ever overwritten.** Two photos sharing a number become
  `..._0042.jpg` and `..._0042-2.jpg`, and the app tells you.
- **Names are made safe:** accents and spaces are removed, and other characters
  become `-`. So `West_Congo` is written `West-Congo` in filenames.
- **`.exe` is intentionally not provided.** Python is already installed, the
  `.bat` opens the app in one click, and PyInstaller executables often trigger
  false antivirus alerts. An `.exe` only makes sense to share with people who do
  not have Python.

---

# Français

## Ce que fait l'outil

Pour chaque photo d'un dossier, il crée une copie qui est :

1. **Allégée** — redimensionnée (par défaut : plus grand côté 2000 px) et
   recompressée (JPEG qualité 85).
2. **Renommée** — `NH_<localité>_<numéro appareil>.jpg`,
   ex. `DSC_0042.JPG → NH_Ngongo_0042.jpg`. Le numéro est celui attribué par
   l'appareil ; rien n'est renuméroté arbitrairement.
3. **Signée** — un filigrane `© Nkodia_Hardy @UMNG` est incrusté sur l'image.
4. **Traçable** — l'EXIF est conservé (date, appareil et **GPS**), et les champs
   Artist, Copyright et Software sont renseignés.
5. **Journalisée** — un `inventory_<localité>_<date>.csv` garde la correspondance
   ancien→nouveau nom et les coordonnées GPS.

## Prérequis

- **Windows** (testé sous Windows 11).
- **Python 3.9+** — installé une fois depuis [python.org](https://python.org)
  (cocher *« tcl/tk and IDLE »* et *« Add python.exe to PATH »*), ou Anaconda.
- **Pillow** — vous n'avez **pas** besoin de l'installer à la main. Au premier
  lancement, l'application l'installe automatiquement pour vous (une connexion
  internet est nécessaire cette fois-là).
- *Optionnel :* pour traiter les fichiers `.heic` d'iPhone :
  ```bash
  pip install pillow-heif
  ```

## Fichiers (à garder ensemble dans un même dossier)

| Fichier | Rôle |
|---------|------|
| `GeoPhotoProcessor.pyw` | L'application (interface graphique) |
| `photo_terrain.py` | Le moteur de traitement (utilisable aussi en ligne de commande) |
| `bootstrap.py` | Setup au premier lancement : vérifie et installe les prérequis |
| `Launch_GeoPhotoProcessor.bat` | Lanceur à double-cliquer sous Windows |
| `README.md` | Ce document |

## Deux façons de lancer

### A) Application autonome — sans Python (recommandé)

Télécharger **`GeoPhotoProcessor.exe`** depuis la page
[**Releases**](https://github.com/HardyNk242/GeoPhoto-Processor/releases) et
double-cliquer dessus. Python est embarqué dans l'exécutable — rien à installer.

- Le premier lancement prend quelques secondes (l'application se décompresse une
  fois).
- Windows SmartScreen peut afficher *« Windows a protégé votre ordinateur »* car
  le fichier n'est pas signé numériquement. Cliquer sur **Informations
  complémentaires → Exécuter quand même**. C'est normal pour un petit outil
  indépendant.

### B) Depuis les sources Python

Double-cliquer sur **`Launch_GeoPhotoProcessor.bat`**.

- **Premier lancement :** une petite fenêtre console vérifie les prérequis et, si
  Pillow manque, le télécharge et l'installe pour vous — puis l'application
  s'ouvre d'elle-même.
- **Tous les lancements suivants :** l'application s'ouvre directement, sans
  console.

Pour un accès rapide : clic droit sur le `.bat` → **Envoyer vers → Bureau
(créer un raccourci)**.

## Compiler le `.exe` soi-même

Lancer **`build_exe.bat`** (utilise PyInstaller). Compiler avec un CPython de
**python.org**, pas Anaconda — le tkinter d'Anaconda ne s'embarque pas
correctement. Le résultat est `dist\GeoPhotoProcessor.exe`.

## Utiliser l'application

1. **Photo folder** — cliquer sur *Select…* et choisir le dossier des photos.
   Le nombre de photos et leur poids total s'affichent en dessous.
2. **Identification** — saisir le **Zone code** (ex. `NH`) et la **Locality**
   (ex. `Ngongo`). Les étiquettes bleue/orange et l'aperçu du renommage se
   mettent à jour en direct.
3. **Image settings** — régler la qualité JPEG, le côté max (0 = taille
   d'origine) et le coin du filigrane (grille 2×2).
4. **Options** — activer la réduction, le filigrane, l'inventaire CSV, les
   sous-dossiers et la *Simulation* (essai à blanc qui n'écrit rien — utile pour
   une première vérification).
5. Cliquer sur **START PROCESSING**. La barre de progression indique
   `% (faites/total)` et le journal liste chaque fichier. Les résultats vont dans
   un nouveau sous-dossier `Processed_<localité>`.

## Ligne de commande (optionnel, pour les gros lots)

À lancer depuis le dossier des photos :

```bash
python photo_terrain.py --locality Ngongo
```

Simuler d'abord, sans rien écrire :

```bash
python photo_terrain.py --locality Ngongo --dry-run
```

| Option | Effet |
|--------|-------|
| `-l`, `--locality` | Nom de la localité (obligatoire) |
| `-p`, `--prefix` | Code de zone / préfixe du nom (défaut `NH`) |
| `--max-size` | Plus grand côté max en px, `0` = pas de redimensionnement (défaut `2000`) |
| `-q`, `--quality` | Qualité JPEG 1–95 (défaut `85`) |
| `-c`, `--copyright` | Texte du filigrane |
| `--position` | `bottom-right`, `bottom-left`, `top-right`, `top-left`, … |
| `--no-watermark` | Ne pas incruster le copyright |
| `-r`, `--recursive` | Inclure les sous-dossiers |
| `--dry-run` | Simulation : afficher sans rien écrire |

## Résultat

- Un sous-dossier **`Processed_<localité>`** à côté de vos photos.
- Les copies JPEG renommées, allégées et filigranées.
- Un inventaire CSV avec ces colonnes :
  `new_name ; original_name ; original_path ; locality ; number ;
  latitude ; longitude ; original_size_MB ; output_size_MB`

**Astuce QGIS :** le CSV contient la `latitude`/`longitude` de chaque photo. Vous
pouvez l'ajouter dans QGIS via *Couche → Ajouter une couche de texte délimité*
(X = longitude, Y = latitude) : chaque photo devient un point sur votre carte,
sans aucune saisie. Les coordonnées sont lues dans l'EXIF ; les colonnes restent
vides pour les photos prises sans GPS.

## Bon à savoir

- **Les originaux ne sont jamais touchés** — seules des copies sont écrites.
- **Aucun fichier n'est jamais écrasé.** Deux photos partageant un numéro
  deviennent `..._0042.jpg` et `..._0042-2.jpg`, et l'application vous le signale.
- **Les noms sont rendus sûrs :** les accents et espaces sont supprimés, les
  autres caractères deviennent `-`. Ainsi `West_Congo` s'écrit `West-Congo` dans
  les noms de fichiers.
- **Le `.exe` n'est volontairement pas fourni.** Python est déjà installé, le
  `.bat` ouvre l'application en un clic, et les exécutables PyInstaller déclenchent
  souvent de fausses alertes antivirus. Un `.exe` n'a d'intérêt que pour partager
  l'outil avec des personnes qui n'ont pas Python.

---

*GeoPhoto Processor v1.0 — © Nkodia Hardy | UMNG*
