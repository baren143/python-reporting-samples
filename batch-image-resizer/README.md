# Batch Image Resizer (Windows)

Resizes every JPG, JPEG, PNG and WEBP image in a folder and saves the copies to a separate output folder. Your original images are never changed.

## Setup (one time)
1. Install Python 3.9 or newer from https://www.python.org/downloads/ and tick **"Add Python to PATH"** during setup.
2. Open Command Prompt in this folder (type `cmd` in the File Explorer address bar and press Enter).
3. Run: `pip install -r requirements.txt`

## Easiest way: double-click
1. Put your images in the `input` folder (it is created the first time you run the script).
2. Open `resize.bat` in Notepad and set `WIDTH` and `HEIGHT`.
3. Double-click `resize.bat`. Resized images appear in the `output` folder.

## Command line (more options)
```
python resize_images.py "C:\Photos" "C:\Photos\resized" --width 800 --height 600
```
| Option | What it does |
|---|---|
| `--width 800` | Target width in pixels |
| `--height 600` | Target height in pixels (give one or both) |
| *(default)* | Keeps the aspect ratio: the image fits inside width x height |
| `--no-keep-aspect` | Stretches to exactly width x height |
| `--quality 92` | JPG/WEBP quality, 1 to 100 (default 92) |
| `--recursive` | Also processes subfolders, keeping the folder structure |
| `--overwrite` | Replaces files already in the output folder (otherwise new copies get `_1`, `_2`) |

## Notes
- Phone photos are rotated correctly (EXIF orientation is applied).
- Transparent PNGs saved as JPG get a solid background, since JPG has no transparency.
- A bad or corrupt file is reported and skipped; the rest still process.
- The output folder must be different from the input folder.

## Tests
`pip install pytest` then `python -m pytest`
