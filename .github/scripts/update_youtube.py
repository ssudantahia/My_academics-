import html
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

PLAYLIST_ID = os.environ.get("YOUTUBE_PLAYLIST_ID", "").strip()
README_PATH = "Bahasa_Inggris/README.md"
START_MARKER = "<!-- YOUTUBE-PLAYLIST:START -->"
END_MARKER = "<!-- YOUTUBE-PLAYLIST:END -->"

if not PLAYLIST_ID:
    sys.exit("Error: YOUTUBE_PLAYLIST_ID belum diisi.")

feed_url = f"https://www.youtube.com/feeds/videos.xml?playlist_id={PLAYLIST_ID}"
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


with open(README_PATH, "r", encoding="utf-8") as f:
    content = f.read()

pattern = re.compile(
    re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
    re.DOTALL,
)

if not pattern.search(content):
    sys.exit(f"Error: Penanda {START_MARKER} dan {END_MARKER} tidak ditemukan di {README_PATH}.")

grid_html = build_grid(videos)
new_section = f"{START_MARKER}\n{grid_html}\n{END_MARKER}"
updated_content = pattern.sub(lambda _: new_section, content, count=1)

with open(README_PATH, "w", encoding="utf-8") as f:
    f.write(updated_content)

print(f"Berhasil memperbarui {len(videos)} video ke {README_PATH}.")
