# -*- coding: utf-8 -*-
"""Writes module_files/languages/<code>/z_coop.csv for every language but Turkish.

Usage: python3 make_languages.py <built module folder> <Modules/Native/languages>
A line of ours that says the same as a line of Native gets the translation of Native. The others come from
tools/languages/texts.json (English -> translations). What is in neither stays English in the game.
The game reads the csv files of a folder one after the other, so z_coop.csv comes after those of Native.
"""
import collections, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "module_files", "languages")
LANGUAGES = ("cns", "ru", "de", "pl", "fr", "es")
plain = lambda text: text.replace("_", " ")
norm = lambda text: re.sub(r"\s+", " ", text.strip())
SPEAKER = {"s67", "reg63"} # name and gender of the player who talks: set before every line of a talk
registers = lambda text: set(re.findall(r"\{((?:reg|s)\d+)(?=[}?])", text))


def table(path):
    rows = collections.OrderedDict()
    if os.path.isfile(path):
        for line in io.open(path, encoding="utf-8-sig").read().splitlines():
            if "|" in line:
                key, text = line.split("|", 1)
                rows.setdefault(key, text)
    return rows


def built(folder):
    """{file of Native: {key: English text}}"""
    read = lambda name: io.open(os.path.join(folder, name), encoding="utf-8", errors="replace").read().split("\n")
    pairs = lambda lines: collections.OrderedDict((l.split(" ", 1)[0], plain(l.split(" ", 1)[1])) for l in lines if " " in l)
    talk, menus = collections.OrderedDict(), collections.OrderedDict()
    for line in read("conversation.txt")[2:]:
        words = line.split()
        if len(words) < 6: continue
        at = 4
        for _ in range(int(words[3])): at += 2 + int(words[at + 1])
        talk[words[0]] = plain(words[at])
    for line in read("menus.txt"):
        words = line.split()
        if line.startswith("menu_"): menus[words[0]] = plain(words[2])
        elif line.startswith(" mno_"):
            at = 0
            while at < len(words):
                key = words[at]; at += 1
                for step in range(2): # conditions, then the text, then consequences
                    count = int(words[at]); at += 1
                    for _ in range(count): at += 2 + int(words[at + 1])
                    if step == 0: menus.setdefault(key, plain(words[at])); at += 1
                at += 1
    return {"game_strings.csv": pairs(read("strings.txt")[2:]), "quick_strings.csv": pairs(read("quick_strings.txt")[1:]),
            "dialogs.csv": talk, "game_menus.csv": menus}


def ours(text): # {man/woman} asks for the player of this computer, the lines of the co-op ask the register of the speaker
    text = text.replace("{playername}", "{s67}")
    return re.sub(r"\{([^{}/?]*)/([^{}/?]*)\}", lambda m: "{reg63?%s:%s}" % (m.group(2), m.group(1)), text)


HAN = re.compile(u"([\u2010-\u2027\u3000-\u303f\u3400-\u9fff\uff00-\uffef])(?=[^ ^])")
def spaced(text): # the game breaks a line only at a space, so the Chinese files of Native have one behind every sign
    return HAN.sub(u"\\1 ", text)


def native_key(key, language):
    """The number behind a line of talk is only its place among lines with the same name. Native 1.171, from which this
    module comes, has more of them than the translations were made for. Compared line by line, v45."""
    name, number = re.match(r"(.*?)(?:\.(\d+))?$", key).groups()
    number = int(number or 0)
    if name == "dlga_start:close_window" and number >= 7:
        if number == 7: return None # new since then
        return "%s.%d" % (name, number - (2 if language == "pl" and number >= 38 else 3))
    if language in ("de", "fr", "es"):
        if name == "dlga_start:lord_start": return "%s.%d" % (name, number - 3) if number >= 4 else None
        if name in ("dlga_lord_start:lord_talk", "dlga_combined_political_quests:political_quest_suggested"): return None
    return key


def main(module, native):
    english = built(module)
    own = json.load(io.open(os.path.join(HERE, "languages", "texts.json"), encoding="utf-8"))
    for language in LANGUAGES:
        theirs = dict((name, table(os.path.join(native, language, name))) for name in english)
        said = {}
        for name, lines in english.items():
            for key, text in lines.items():
                there = theirs[name].get(native_key(key, language) if name == "dialogs.csv" else key, "")
                if there.strip() and there.count("{") == there.count("}") and registers(there) <= registers(text) | SPEAKER: said.setdefault(norm(text), there)
        for text, there in list(said.items()): said.setdefault(norm(ours(text)), ours(there))
        turkish = table(os.path.join(OUT, "tr", "quick_strings.csv"))
        rows, missing = [], 0
        for name in ("game_strings.csv", "game_menus.csv", "dialogs.csv", "quick_strings.csv"):
            for key, text in english[name].items():
                there = theirs[name].get(key, "")
                if there.strip() and registers(there) <= registers(text): continue # Native has it
                if name == "dialogs.csv": continue # the co-op talks with lines of its own (str_coop_dt_*)
                if name == "quick_strings.csv" and key not in turkish: continue # a name for the servers, not a text for players
                if "{!}" in text or not re.search("[A-Za-z]{2}", re.sub(r"\{[^{}]*\}", "", text)): continue
                found = own.get(norm(text), {}).get(language) or said.get(norm(text))
                if not found and key.endswith("_c"): # v61b: the same text with a space before it, for the middle of a line. Only WSE2 has these
                    base = theirs[name].get(key[:-2], "")
                    if base.strip() and base.count("{") == base.count("}") and registers(base) <= registers(text): found = " " + base.strip()
                if found and "str_coop_dt_" in key: found = ours(found) # the English line may not name the speaker, the other language does
                if found: rows.append((key, found.replace("|", "/")))
                else:
                    missing += 1
                    if there.strip(): rows.append((key, text.replace("|", "/"))) # Native means another line with this key
        path = os.path.join(OUT, language)
        if not os.path.isdir(path): os.makedirs(path)
        with io.open(os.path.join(path, "z_coop.csv"), "w", encoding="utf-8", newline="\r\n") as out:
            if language == "cns": rows = [(key, spaced(text)) for key, text in rows]
            out.write("".join("%s|%s\n" % row for row in rows))
        print("%s: %d lines, %d stay English" % (language, len(rows), missing))


if __name__ == "__main__":
    main(*sys.argv[1:3])
