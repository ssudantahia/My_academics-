import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

URL_PATTERN = re.compile(r"<!--\s*YOUTUBE-PLAYLIST-URL:\s*(.*?)\s*-->", re.IGNORECASE)
START_MARKER = "<!-- YOUTUBE-PLAYLIST:START -->"
END_MARKER = "<!-- YOUTUBE-PLAYLIST:END -->"
MARKER_PATTERN = re.compile(
    re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
    re.DOTALL,
)

PLACEHOLDER_PREFIXES = ("ISI_", "GANTI_", "BELUM", "CONTOH", "TEMPEL")


def extract_playlist_id(raw_value: str) -> str:
    value = raw_value.strip()
    if not value or value.upper().startswith(PLACEHOLDER_PREFIXES):
        return ""
    match = re.search(r"[?&]list=([A-Za-z0-9_-]+)", value)
    if match:
        return match.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{10,}", value):
        return value
    return ""


def fetch_videos(playlist_id: str) -> list[dict]:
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
        if vid_el is None or title_el is None or not vid_el.text or not title_el.text:
            continue
        videos.append({
            "id": vid_el.text.strip(),
            "title": html.escape(title_el.text.strip()),
            "date": pub_el.text[:10] if pub_el is not None and pub_el.text else "",
        })
    return videos


def build_section(playlist_id: str, items: list[dict]) -> str:
    playlist_url = f"https://www.youtube.com/playlist?list={playlist_id}"
    header = (
        '<div align="center">\n\n'
        f'[![Playlist YouTube](https://img.shields.io/badge/Playlist-Buka_di_YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white)]({playlist_url})\n\n'
        "</div>\n\n"
    )

    if not items:
        return header + '<p align="center"><em>Belum ada video publik di playlist ini.</em></p>'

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
    return header + "\n".join(rows)


def process_readme(readme_path: Path) -> str:
    content = readme_path.read_text(encoding="utf-8")
    url_match = URL_PATTERN.search(content)
    if not url_match:
        return "skip"

    raw_value = url_match.group(1)
    playlist_id = extract_playlist_id(raw_value)
    if not playlist_id:
        print(f"[LEWATI] {readme_path}: Link playlist belum diisi atau tidak valid ({raw_value!r}).")
        return "skip"

    videos = fetch_videos(playlist_id)
    rendered = build_section(playlist_id, videos)
    new_block = f"{START_MARKER}\n{rendered}\n{END_MARKER}"

    if MARKER_PATTERN.search(content):
        updated = MARKER_PATTERN.sub(lambda _: new_block, content, count=1)
    else:
        updated = content.rstrip() + f"\n\n---\n\n## Kisi-Kisi Video Playlist YouTube\n\n{new_block}\n"

    if updated != content:
        readme_path.write_text(updated, encoding="utf-8")
        print(f"[OK] {readme_path} diperbarui ({len(videos)} video).")
    else:
        print(f"[SAMA] {readme_path} sudah mutakhir ({len(videos)} video).")
    return "ok"


def main() -> None:
    readmes = [
        p for p in sorted(Path(".").rglob("README.md"))
        if not any(part.startswith(".") for part in p.parts)
    ]

    ok_count = 0
    error_count = 0

    for readme in readmes:
        try:
            status = process_readme(readme)
            if status == "ok":
                ok_count += 1
        except Exception as exc:
            error_count += 1
            print(f"[GAGAL] {readme}: {exc}")

    print(f"\nRingkasan: {ok_count} berhasil diproses, {error_count} gagal.")
    if ok_count == 0 and error_count > 0:
        sys.exit("Semua playlist gagal diambil. Periksa link atau visibilitas playlist YouTube.")


if __name__ == "__main__":
    main()
