#!/usr/bin/env python3
"""Скачивает последний .zip-релиз и распаковывает в ~/Documents/eaglercraft launcher."""
import json
import os
import shutil
import tempfile
import urllib.error
import urllib.request
import zipfile

API = "https://api.github.com/repos/sashkaNN-lang/eaglercraft-launcher-ios/releases"
DEST = os.path.expanduser("~/Documents/eaglercraft launcher")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "eagler-updater"})
    return urllib.request.urlopen(req, timeout=60)


def find_zip():
    with get(API) as r:
        releases = json.load(r)  # новые идут первыми, включая pre-release
    for rel in releases:
        for asset in rel.get("assets", []):
            if not rel.get("draft") and asset["name"].lower().endswith(".zip"):
                return rel["tag_name"], asset["browser_download_url"]
    raise RuntimeError("в релизах нет приложенного .zip")


def download(url, path):
    with get(url) as r, open(path, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(256 * 1024):
            f.write(chunk)
            done += len(chunk)
            info = f"{done * 100 // total}%" if total else f"{done >> 20} МБ"
            print("\rСкачиваю:", info, end="", flush=True)
    print()
    if total and done != total:
        raise RuntimeError("загрузка оборвалась, запустите ещё раз")


def extract(path, dest):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.startswith("__MACOSX/")]
        # убираем общую внешнюю папку архива, если она есть
        tops = {n.split("/")[0] for n in names}
        prefix = ""
        if len(tops) == 1:
            top = tops.pop()
            if top != "versions" and all(n.startswith(top + "/") for n in names):
                prefix = top + "/"
        root = os.path.realpath(dest)
        for name in names:
            rel = name[len(prefix):]
            if not rel or name.endswith("/"):
                continue
            target = os.path.realpath(os.path.join(root, rel))
            if not target.startswith(root + os.sep):
                continue  # защита от путей за пределы папки
            if rel == "ios_launcher.py" and os.path.exists(target):
                print("ios_launcher.py уже есть, оставляю ваш")
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(name) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)


def main():
    try:
        tag, url = find_zip()
        print("Релиз:", tag)
        os.makedirs(DEST, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=DEST) as tmp:
            archive = os.path.join(tmp, "release.zip")
            download(url, archive)
            print("Распаковываю...")
            extract(archive, DEST)
        print("Готово:", DEST)
    except urllib.error.HTTPError as e:
        print("Ошибка GitHub:", e.code, e.reason)
    except Exception as e:
        print("Ошибка:", e)


if __name__ == "__main__":
    main()
