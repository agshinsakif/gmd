# MP3 Downloader

A small YouTube to MP3 page for personal use. It runs on your computer. Your iPhone opens it over Wi-Fi.
Only download videos you own or have permission to download.

## Setup (one time)
Install Python 3.10 or newer from python.org. Then open a terminal in this folder.

Mac:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt

Windows:

    py -m venv .venv
    .venv\Scripts\pip install -r requirements.txt

## Start
Mac: `.venv/bin/python app.py`
Windows: `.venv\Scripts\python app.py`

The terminal shows two addresses. Type the iPhone one into Safari.
The computer and the iPhone must be on the same Wi-Fi.
If your computer asks about incoming connections, allow them on your home network only.

## On the iPhone
Paste a link, tap **Download**, then tap **Download** again in the Safari popup.
The file is saved in Files > Downloads (check Settings > Apps > Safari > Downloads).

## If YouTube downloads stop working
    .venv/bin/pip install -U "yt-dlp[default]"        (Mac)
    .venv\Scripts\pip install -U "yt-dlp[default]"    (Windows)
