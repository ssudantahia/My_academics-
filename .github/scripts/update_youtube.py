import html
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

# =========================================================================
# DAFTAR PLAYLIST OTOMATIS
# Format: "Jalur/Folder/README.md": "ID_PLAYLIST_YOUTUBE",
# =========================================================================
PLAYLISTS = {
    "Bahasa_Inggris/README.md": "PLPOSHkDXY5-nftQm9PdPLjiwkijaI4f9H",
    "Dasar_Pemrograman/README.md": "V_E2WuBTFDE?si=rCGtk7ymNfLwLowG",
    # Contoh jika suatu saat menambah playlist lain (hapus tanda # di depan):
    # "Dasar_Pemrograman/README.md": "ID_PLAYLIST_DASAR_PEMROGRAMAN",
    # "Peningkatan_Mandiri/Cybersecurity/README.md": "ID_PLAYLIST_CYBERSECURITY",
}

START_MARKER = "<!-- YOUTUBE-PLAYLIST:START -->"
END_MARKER = "<!-- YOUTUBE-PLAYLIST:END -->"


def fetch_videos(playlist_id):
    feed_url = f"https://www.youtube.com/feeds/videos.xml?playlist_id={playlist_id}"
    req = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        xml_data = response.read()

    root = ET.fromstring(xml_data)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }

    videos = []
    for entry in root.findall("atom:entry", ns):
        vid_el = entry.find("yt:videoId", ns)
        title_el = entry.find("atom:title", ns)
        pub_el = entry.find("atom:published", ns)
        if vid_el is None or title_el is None:
            continue
        videos.append({
            "id": vid_el.text.strip(),
            "title": html.escape(title_el.text.strip()),
            "date": pub_el.text[:10] if pub_el is not None and pub_el.text else "",
        })
    return videos


def build_grid(items):
    if not items:
        return '<p align="center"><em>Belum ada video publik di playlist ini.</em></p>'
    rows = ["<table>"]
    for i in range(0, len(items), 2):
        rows.append("  <tr>")
        for video in items[i:i + 2]:
            url = f"https://www.youtube.com/watch?v={video['id']}"
            thumb = f"https://img.youtube.com/vi/{video['id']}/mqdefault.jpg"
            badge = "https://img.shields.io/badge/Tonton_di_YouTube-FF0000?style=flat-square&logo=youtube&logoColor=white"
            cell = (
                f'    <td width="50%" align="center" valign="top">\n'
                f'      <a href="{url}"><img src="{thumb}" width="100%" alt="{video["title"]}" /></a><br>\n'
                f'      <strong>{video["title"]}</strong><br>\n'
                f'      <sub>Dipublikasikan: {video["date"]}</sub><br><br>\n'
                f'      <a href="{url}"><img src="{badge}" alt="Tonton di YouTube" /></a>\n'
                f'    </td>'
            )
            rows.append(cell)
        if len(items[i:i + 2]) == 1:
            rows.append('    <td width="50%"></td>')
        rows.append("  </tr>")
    rows.append("</table>")
    return "\n".join(rows)


def update_readme(readme_path, playlist_id):
    if not os.path.exists(readme_path):
        print(f"[LEWATI] File tidak ditemukan: {readme_path}")
        return False

    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(content):
        print(f"[LEWATI] Penanda tidak ditemukan di: {readme_path}")
        return False

    videos = fetch_videos(playlist_id)
    grid_html = build_grid(videos)
    new_section = f"{START_MARKER}\n{grid_html}\n{END_MARKER}"
    updated_content = pattern.sub(lambda _: new_section, content, count=1)

    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(updated_content)

    print(f"[OK] {readme_path} diperbarui ({len(videos)} video).")
    return True


def main():
    if not PLAYLISTS:
        sys.exit("Error: Daftar PLAYLISTS masih kosong.")

    failed = []
    for path, pid in PLAYLISTS.items():
        try:
            ok = update_readme(path, pid.strip())
            if not ok:
                failed.append(path)
        except Exception as exc:
            print(f"[ERROR] Gagal memproses {path}: {exc}")
            failed.append(path)

    if failed:
        sys.exit(f"Selesai dengan kendala pada: {', '.join(failed)}")


if __name__ == "__main__":
    main()
