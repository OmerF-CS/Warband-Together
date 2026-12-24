# -*- coding: utf-8 -*-
from pathlib import Path
import re
import sys

PAT = re.compile(r"\{(?:s|reg)\d+[^}]*\}")

def parse_csv(path):
    data = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or "|" not in line:
                continue
            k, v = line.split("|", 1)
            data[k.strip()] = v
    return data

def main():
    root = Path(__file__).resolve().parents[1]
    base_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "module_files" / "languages"
    if not (base_dir / "tr/coop_strings.csv").exists():
        if (base_dir / "quick_strings.txt").is_file():
            from validate_release import validate_localizations
            validate_localizations(base_dir)
            rows = (base_dir / "quick_strings.txt").read_text(encoding="utf-8").splitlines()
            if int(rows[0]) != len(rows)-1 or any(len(row.split(None, 1)) != 2 for row in rows[1:]):
                raise ValueError("Invalid compiled quick strings")
            base_dir = base_dir / "languages"
        for name in ("quick_strings.csv", "game_menus.csv"):
            rows = parse_csv(base_dir / "tr" / name)
            if not rows or any(not key or (name == "quick_strings.csv" and not value.strip()) for key, value in rows.items()):
                raise ValueError("Missing or empty Turkish translation in " + name)
            print("[OK]", name, len(rows))
        return
    tr_path = base_dir / "tr/coop_strings.csv"
    en_path = base_dir / "en/coop_strings.csv"
    tr_map = parse_csv(tr_path)
    en_map = parse_csv(en_path)
    assert set(tr_map.keys()) == set(en_map.keys()), "TR ve EN anahtar listeleri eslesmiyor!"
    for k in sorted(tr_map.keys()):
        tr_ph = PAT.findall(tr_map[k])
        en_ph = PAT.findall(en_map[k])
        assert tr_ph == en_ph, f"Yer tutucu uyusmazligi ({k}): TR={tr_ph} vs EN={en_ph}"
    print(f"[OK] {len(tr_map)} anahtar dogrulandi (TR/EN yer tutucular birebir eslesiyor).")

if __name__ == "__main__":
    main()
