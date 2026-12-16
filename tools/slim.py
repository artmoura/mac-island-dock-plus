"""Cuts what this fork doesn't use out of the original mod's source:
the interface's languages other than English and Portuguese (in the code and
in Windhawk's settings page), the export of the texts to translate, and the
manual in the mod's page (its credits and license stay).

    python tools/slim.py original.wh.cpp slim.wh.cpp

update-upstream.sh runs it on each new version before merging it, so the
"upstream" branch is the original already cut and the merges stay small.
Every cut must find its place exactly once: when the original changes one,
this stops and says which, and nothing is written.
"""
import re
import sys


class Moved(Exception):
    pass


def once(text, what):
    count = text.count(what)
    if count != 1:
        raise Moved(f"{count} times instead of once: {what[:90]!r}")


def swap(text, old, new):
    once(text, old)
    return text.replace(old, new)


def cut(text, start, end, new=""):
    """From `start` up to `end` (which stays)."""
    once(text, start)
    at = text.index(start)
    to = text.find(end, at + len(start))
    if to < 0:
        raise Moved(f"no end after {start[:60]!r}: {end[:60]!r}")
    return text[:at] + new + text[to:]


def drop_lines(text, pattern, least):
    text, count = re.subn(pattern, "", text, flags=re.M)
    if count < least:
        raise Moved(f"{count} lines, {least} at least: {pattern}")
    return text


def block(text, start, end):
    once(text, start)
    once(text, end)
    return text.index(start), text.index(end)


def slim_settings(text):
    """The settings' names, descriptions and options in other languages."""
    a, b = block(text, "// ==WindhawkModSettings==",
                 "// ==/WindhawkModSettings==")
    kept = []
    skip = None  # The indent of the key being dropped.
    dropped = 0
    for line in text[a:b].split("\n"):
        indent = len(line) - len(line.lstrip(" "))
        if skip is not None:
            # Its list ("- value: name", at the key's own indent), or its
            # text on more lines (further in).
            if line.strip() and (indent > skip[0] or (
                    skip[1] and indent == skip[0] and
                    line.lstrip().startswith("- "))):
                continue
            skip = None
        key = re.match(r" *(- )?\$(name|description|options):([a-z]{2}"
                       r"(?:-[A-Z]{2})?):(.*)$", line)
        if key and key[3] != "pt-BR":
            if key[1]:
                raise Moved(f"a setting starts with a language: {line}")
            skip = (indent, key[2] == "options" and not key[4].strip())
            dropped += 1
            continue
        kept.append(line)
    if dropped < 100:
        raise Moved(f"only {dropped} settings' texts in other languages")
    return text[:a] + "\n".join(kept) + text[b:]


def slim_readme(text):
    a, b = block(text, "// ==WindhawkModReadme==",
                 "// ==/WindhawkModReadme==")
    readme = text[a:b]

    def section(title):
        found = re.search(rf"^{title}\n.*?(?=^## |^\*/)", readme,
                          re.M | re.S)
        if not found:
            raise Moved(f"the readme has no {title!r}")
        return found[0].rstrip() + "\n\n"

    return (text[:a] + "// ==WindhawkModReadme==\n/*\n"
            "# Mac Island & Dock (fork)\n\n"
            "A fork of **Mac Island & Dock** by caliberda, in English and "
            "Portuguese only.\n"
            "The original, with its manual and other languages:\n"
            "https://github.com/ramensoftware/windhawk-mods/blob/main/mods/"
            "mac-island-dock.wh.cpp\n\n" +
            section("## Credits") + section("## License").rstrip() +
            "\n*/\n" + text[b:])


def slim_notes(text):
    """What's new: each version's English and Portuguese texts."""
    start = "const ReleaseNotes kReleaseNotes[] = {\n"
    end = "};\nconstexpr int kReleaseNotesCount"
    a, b = block(text, start, end)
    a += len(start)

    def version(found):
        # A text ends at a line ending with a comma.
        texts = re.split(r'(?<="),\n', found[2])
        if len(texts) < 2:
            raise Moved("a version's notes without Portuguese")
        return found[1] + ",\n".join(texts[:2]) + "}},\n"

    notes, count = re.subn(
        r'(    \{L"[\d.]+",\n     \{\n)(.*?)\}\},\n', version, text[a:b],
        flags=re.S)
    if not count:
        raise Moved("no release notes")
    return text[:a] + notes + text[b:]


def slim_languages(text):
    text = cut(text, "// The island's texts in Chinese (Simplified), by their",
               "// The language of the island's own texts: the one chosen")
    text = cut(text, "enum class TextLanguage {\n", "// The one chosen in the",
               "enum class TextLanguage { English, Portuguese };\n\n")
    text = cut(text, "// island): 0 like Windows, then the languages above",
               "int g_textLanguage = 0;",
               "// island): 0 like Windows, 1 English, 2 Portuguese.\n")
    text = swap(text, "constexpr int kTextLanguages = 15;",
                "constexpr int kTextLanguages = 2;")
    text = slim_notes(text)
    text = cut(text, "// The island's language for a Windows display language:",
               "TextLanguage IslandTextLanguage() {",
               "// The island's language for a Windows display language.\n"
               "TextLanguage TextLanguageOfLangId(LANGID id) {\n"
               "    return PRIMARYLANGID(id) == LANG_PORTUGUESE\n"
               "               ? TextLanguage::Portuguese\n"
               "               : TextLanguage::English;\n"
               "}\n\n")
    text = cut(text, "constexpr PCWSTR kTextLocales[kTextLanguages] = {",
               "\n// The names in dates",
               "constexpr PCWSTR kTextLocales[kTextLanguages] = "
               "{L\"en-US\", L\"pt-BR\"};\n")
    # The tables' reader, the translators and the file to translate.
    text = cut(text, "// A text of a language's table and its English one",
               "// Presses keys together (a shortcut), then lets them go",
               "// The island's own texts, in English or Portuguese.\n"
               "PCWSTR Tr(PCWSTR english, PCWSTR portuguese) {\n"
               "    return IslandTextLanguage() == TextLanguage::Portuguese\n"
               "               ? portuguese\n"
               "               : english;\n"
               "}\n\n"
               "// The code of each language, in TextLanguage's order.\n"
               "constexpr PCWSTR kTextLanguageCodes[kTextLanguages] = "
               "{L\"en\", L\"pt\"};\n\n")
    # The flags.
    text = cut(text, "        case TextLanguage::Chinese:\n"
               "        case TextLanguage::TraditionalChinese:\n"
               "            band(", "    }\n    target->PopLayer();")
    text = cut(text, "    auto star = [&]", "    target->PushLayer(")
    # The languages' names in the settings.
    text = cut(text, "                   : language == 2 ? L\"Português\"\n",
               "        }\n",
               "                                   : L\"Português\";\n")
    text = cut(text, "     L\" Language English Portuguese Chinese German \"\n",
               "    {kChoiceNotesLanguage, L\"Language of the notes\"",
               "     L\" Language English Portuguese Idioma inglês "
               "português \"},\n")
    text = cut(text, "    const PCWSTR translator =\n",
               "                        rect.right - textLeft >",
               "    const bool detail = id == kChoiceIconPack &&\n")
    text = swap(text, "field; a language's: its translator's GitHub name.)",
                "field.)")
    text = cut(text, "                    translator ? L\"@\"",
               "                    m_linkFormat.get(),",
               "                    IconPackDetail(index),\n")
    return text


def slim_translate(text):
    """The settings' "Help translate" row and its file."""
    text = cut(text, "    // Saves the island's texts to translate or review",
               "    // °C or °F on the weather (see weatherUnit).")
    text = cut(text, "        case kChoiceTranslate:\n            return 1;\n",
               "        case kChoiceVisualizerColor:")
    text = cut(text, "// The name of the \"Help translate\" row:",
               "PCWSTR ThemeName(int index);")
    text = cut(text, "        case kChoiceTranslate:\n"
               "            return Tr(L\"Save texts\"",
               "        case kChoiceBackup:")
    text = cut(text, "    // How saving the texts to translate went",
               "    void StartBackupDialog(bool save);")
    text = swap(text, "    void StartTranslateDialog();\n", "")
    text = cut(text, "    // The island's texts to translate (see "
               "TranslationJson), not a backup:", "};\n")
    text = swap(text, """            job->translate
                ? COMDLG_FILTERSPEC{Tr(L"Texts to translate (*.json)",
                                       L"Textos para traduzir (*.json)"),
                                    L"*.json"}
                : COMDLG_FILTERSPEC{Tr(L"Island backup (*.txt)",
                                       L"Backup da ilha (*.txt)"),
                                    L"*.txt"},
""", """            {Tr(L"Island backup (*.txt)", L"Backup da ilha (*.txt)"),
             L"*.txt"},
""")
    text = swap(text, "job->translate ? L\"json\" : L\"txt\"", "L\"txt\"")
    text = cut(text, "        if (job->translate) {\n"
               "            dialog->SetTitle(", "if (job->save) {\n"
               "            dialog->SetTitle(", "        ")
    text = swap(text, "            job->path = path;\n", "")
    text = cut(text, "                // UTF-8 with its mark (not the texts",
               "                bytes += EncodeUtf8(job->text);",
               "                // UTF-8 with its mark.\n"
               "                std::string bytes = \"\\xEF\\xBB\\xBF\";\n")
    text = cut(text, "// The island's texts to translate saved to a file the",
               "// The logs saved to a file the user picks")
    text = cut(text, "    {kChoiceTranslate, nullptr, nullptr,", "};\n")
    text = swap(text, """                : id == kChoiceTranslate
                    ? TranslateRowName(m_translateStatus)
""", "")
    for after in ("        {SettingKind::Place, 0,",
                  "        {SettingKind::Choice, kChoiceNotches,"):
        first = "        {SettingKind::Choice, kChoiceTranslate,\n"
        if first not in text:
            raise Moved("the translate row's description")
        at = text.index(first)
        to = text.find(after, at)
        if not 0 < to - at < 800:
            raise Moved("the end of the translate row's description")
        text = text[:at] + text[to:]
    text = swap(text, "            {(int)SettingKind::Choice, "
                "kChoiceTranslate, kSectionLanguage},\n", "")
    text = swap(text, """                                              id == kChoiceNotesLanguage ||
                                              id == kChoiceTranslate
""", "                                              id == kChoiceNotesLanguage\n")
    text = swap(text, """    } else if (id == kChoiceTranslate) {
        StartTranslateDialog();
""", "")
    text = cut(text, "        if (job->translate) {\n            m_translate",
               "if (job->logs) {\n            m_logsStatus", "        ")
    # What is left: the lists of choices with a "case" each.
    text = drop_lines(text, r"^        case kChoiceTranslate:\n", 3)
    text = drop_lines(text, r"^    m_translateStatus\.clear\(\);\n", 1)
    for left in ("kChoiceTranslate", "ranslateStatus", "->translate"):
        if left in text:
            raise Moved(f"still there: {left}")
    return text


def slim(text):
    text = drop_lines(text, r"^// @(name|description):(?!pt-BR)\S+ .*\n", 2)
    for step in (slim_readme, slim_settings, slim_languages, slim_translate):
        text = step(text)
    return text


def main():
    source, target = sys.argv[1:3]
    with open(source, encoding="utf-8", newline="") as file:
        text = file.read()
    crlf = "\r\n" in text
    try:
        text = slim(text.replace("\r\n", "\n"))
    except Moved as error:
        sys.stderr.write(f"slim.py: the original changed: {error}\n")
        return 1
    with open(target, "w", encoding="utf-8", newline="") as file:
        file.write(text.replace("\n", "\r\n") if crlf else text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
