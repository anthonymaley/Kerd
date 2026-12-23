"""Every relative link and anchor under skills/ resolves.

Skills link into each other's guides by section, and Conductor's guides were split by
stage on 2026-12-22, so a moved heading would leave a dead link no other test sees.
Anchors follow GitHub's slugs, plus explicit `<a id>` tags. Links inside code fences or
inline code are examples, not links, and are skipped.
"""
from pathlib import Path
import re
import unittest
from urllib.parse import unquote

REPO = Path(__file__).resolve().parents[4]
SKILLS = REPO / "skills"
DEST = r"(?:<([^<>\n]*)>|((?:[^\s()<>]|\([^\s()]*\))+))"
TITLE = r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?"
LINK = re.compile(r"\]\(\s*" + DEST + TITLE + r"\s*\)")
DEFINITION = re.compile(r"^ {0,3}\[([^\]]+)\]:[ \t]*\n?[ \t]*" + DEST + TITLE + r"[ \t]*$", re.M)
REFERENCE = re.compile(r"\[([^\[\]]+)\]\[([^\[\]]*)\]")
EXTERNAL = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


def prose(text):
    """The text with fenced blocks and inline code blanked, line count kept."""
    out, fence = [], None
    for line in text.splitlines():
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if fence:
            if mark and mark.group(1).startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            out.append("")
        elif mark:
            fence = mark.group(1)
            out.append("")
        else:
            out.append(line)
    return "\n".join(out)


def without_code_spans(text):
    return re.sub(r"(`+)(?!`).+?(?<!`)\1(?!`)", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def slug(heading):
    heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading.strip())
    heading = re.sub(r"[^\w\- ]", "", heading.lower().replace("`", ""))
    return heading.replace(" ", "-")


def anchors(path):
    text = prose(path.read_text(encoding="utf-8"))
    found = {a or b for a, b in re.findall(r"<[a-z][a-z0-9]*\s[^>]*?\b(?:id|name)=(?:\"([^\"]+)\"|'([^']+)')", text, re.I)}
    seen = {}
    # `# Heading`, and a line underlined with = or -.
    for match in re.finditer(r"^ {0,3}#{1,6}[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$"
                             r"|^ {0,3}([^\s#>|\-*+][^\n]*?)[ \t]*\n {0,3}(?:=+|-+)[ \t]*$", text, re.M):
        base = slug(match.group(1) or match.group(2))
        count = seen.get(base, 0)
        seen[base] = count + 1
        found.add(base if count == 0 else f"{base}-{count}")
    return found


def targets(text):
    """Every link destination in the text: inline, image and reference definitions."""
    return [a or b for a, b in LINK.findall(text)] + [a or b for _, a, b in DEFINITION.findall(text)]


def broken_links(path, root):
    problems = []
    text = without_code_spans(prose(path.read_text(encoding="utf-8")))
    here = path.relative_to(root)
    for target in targets(text):
        if EXTERNAL.match(target):
            continue
        # Split first, decode after: %23 in a file name is not the start of an anchor.
        name, _, anchor = target.partition("#")
        name, anchor = unquote(name), unquote(anchor)
        there = (path.parent / name).resolve() if name else path
        if not there.exists():
            problems.append(f"{here}: {target}: no such file")
        elif anchor and there.suffix.lower() == ".md" and anchor not in anchors(there):
            problems.append(f"{here}: {target}: no such heading")
    defined = {" ".join(label.lower().split()) for label, _, _ in DEFINITION.findall(text)}
    for label, ref in REFERENCE.findall(text):
        if " ".join((ref or label).lower().split()) not in defined:
            problems.append(f"{here}: [{label}][{ref}]: no such reference")
    return problems


class LinksResolveTests(unittest.TestCase):
    def test_every_relative_link_and_anchor_under_skills_resolves(self):
        files = sorted(SKILLS.rglob("*.md"))
        self.assertGreater(len(files), 40)
        checked = sum(len(targets(without_code_spans(prose(f.read_text(encoding="utf-8"))))) for f in files)
        self.assertGreater(checked, 100, "the link pattern stopped matching the guides")
        found = sorted({p for f in files for p in broken_links(f, REPO)})
        self.assertEqual(found, [])


class CheckerTests(unittest.TestCase):
    """The checker itself fails on what it is there to catch."""

    def setUp(self):
        import tempfile
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name).resolve()
        (self.root / "b.md").write_text("# One thing, done\n\n<a id=\"old\"></a>\n\n```\n# In a fence\n```\n",
                                        encoding="utf-8")

    def broken(self, text):
        page = self.root / "a.md"
        page.write_text(text, encoding="utf-8")
        return broken_links(page, self.root)

    def test_good_links_pass(self):
        self.assertEqual(self.broken("# Here\n[a](b.md) [b](b.md#one-thing-done) [c](b.md#old) [d](#here) "
                                     "[e](https://example.com/x#y) `[f](gone.md)`\n```\n[g](gone.md)\n```\n"), [])

    def test_a_wrapped_link_is_still_checked(self):
        self.assertEqual(len(self.broken("see [a link\nover two lines](gone.md)\n")), 1)

    def test_missing_file_heading_and_fenced_heading_fail(self):
        for text in ("[a](gone.md)\n", "[a](b.md#gone)\n", "[a](b.md#in-a-fence)\n", "[a](#gone)\n"):
            with self.subTest(text=text):
                self.assertEqual(len(self.broken(text)), 1)

    def test_other_link_forms_are_checked(self):
        (self.root / "c d (e).md").write_text("Under\n=====\n\n<a name='one'></a>\n<h2 id='two'>x</h2>\n",
                                              encoding="utf-8")
        (self.root / "F.MD").write_text("# Up\n", encoding="utf-8")
        good = ("[a](<c d (e).md>)\n", "[a](c%20d%20(e).md#under)\n", "[a](<c d (e).md#one>)\n",
                "[a](<c d (e).md#two> 'title')\n", "[a][x]\n\n[x]: b.md#one-thing-done 'title'\n",
                "[b.md][]\n\n[b.md]: <b.md>\n", "[a](F.MD#up (title))\n")
        for text in good:
            with self.subTest(good=text):
                self.assertEqual(self.broken(text), [])
        bad = ("[a](<c gone.md>)\n", "[a](c%20d%20(e).md#over)\n", "[a](gone(1).md)\n",
               "[a](gone.md 'title')\n", "[a][x]\n\n[x]: gone.md\n", "[a][nowhere]\n",
               "[a](F.MD#down)\n", "![pic](gone.png)\n", "[[1]](gone.md)\n", "[a](b%23one.md)\n")
        for text in bad:
            with self.subTest(bad=text):
                self.assertEqual(len(self.broken(text)), 1)


if __name__ == "__main__":
    unittest.main()
