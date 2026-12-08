import re
import urllib.request
from pathlib import Path

SOURCE_URL = "http://www.cdnas.asia:40090/u/y26o10f2/m3"
PLAYLIST = Path("1.m3u")
KU9_PLAYLIST = Path("1-ku9.m3u")

def parse_entries(text):
    lines = [line.strip() for line in text.replace("\\r", "").split("\\n") if line.strip()]
    entries = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF:") and i + 1 < len(lines):
            info, url = lines[i], lines[i + 1]
            if not url.startswith("#"):
                name_match = re.search(r",([^,]*)$", info)
                name = name_match.group(1).strip() if name_match else ""
                tvg_match = re.search(r'tvg-name="([^"]*)"', info)
                tvg_name = tvg_match.group(1).strip() if tvg_match else ""
                entries.append((info, url, name, tvg_name))
                i += 2
                continue
        i += 1
    return entries

def main():
    original = PLAYLIST.read_text(encoding="utf-8-sig")
    request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        upstream = response.read().decode("utf-8-sig", errors="replace")

    source_entries = parse_entries(upstream)
    lookup = {}
    for info, url, name, tvg_name in source_entries:
        for key in (name, tvg_name):
            if key:
                lookup[key] = url

    lines = original.replace("\\r", "").split("\\n")
    updated = []
    matches = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        updated.append(line)
        if line.startswith("#EXTINF:") and i + 1 < len(lines):
            name_match = re.search(r",([^,]*)$", line)
            name = name_match.group(1).strip() if name_match else ""
            tvg_match = re.search(r'tvg-name="([^"]*)"', line)
            tvg_name = tvg_match.group(1).strip() if tvg_match else ""
            new_url = lookup.get(name) or lookup.get(tvg_name)
            old_url = lines[i + 1].strip()
            if new_url and old_url and not old_url.startswith("#"):
                updated.append(new_url)
                if new_url != old_url:
                    matches += 1
            else:
                updated.append(lines[i + 1])
            i += 2
        else:
            i += 1

    if matches:
        PLAYLIST.write_text("\\n".join(updated).rstrip() + "\\n", encoding="utf-8")
        print(f"Updated {matches} stream URL(s); kept the curated channel list and metadata.")
    else:
        print("No stream URLs changed.")

    # Create a Ku9-friendly copy: keep all channel entries and URLs, simplify only the header.
    current = PLAYLIST.read_text(encoding="utf-8-sig")
    ku9_lines = current.replace("\\r", "").splitlines()
    if ku9_lines:
        ku9_lines[0] = "#EXTM3U"
    KU9_PLAYLIST.write_text("\\n".join(ku9_lines).rstrip() + "\\n", encoding="utf-8")
    print(f"Generated {KU9_PLAYLIST} with {len(parse_entries(KU9_PLAYLIST.read_text(encoding='utf-8')))} channels.")

if __name__ == "__main__":
    main()
