#!/usr/bin/env python3
"""Generates the SVGs for README.md, styled like https://alexjonker.dev"""
import base64, html, io, json, os, re, textwrap, urllib.request
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
FONT, OUT = HERE / "src" / "fonts" / "CascadiaCode.ttf", HERE / "assets"

USER = "alexjonker"

ABOUT = ["I'm a student Software Developer", "from the Netherlands.", "I enjoy coding and homelabbing."]
FETCH = {"Host": "Framework 13", "OS": "Artix Linux", "WM": "mango", "Shell": "fish", "Terminal": "foot", "Theme": "Gruvbox", "Editor": "VSCodium"}
STACK = ["C# / .NET", "Blazor", "Linux", "Docker", "Proxmox", "Git"]

# gruvbox dark and light
THEMES = {
    OUT: {"bg": "#1d2021", "surface": "#282828", "border": "#3c3836", "text": "#ebdbb2", "muted": "#a89984", "accent": "#7daea3"},
    OUT / "light": {"bg": "#f9f5d7", "surface": "#fbf1c7", "border": "#d5c4a1", "text": "#3c3836", "muted": "#665c54", "accent": "#45707a"},
}

PAD = 8  # gap between cards
ADVANCE = 1200 / 2048  # Cascadia Code glyph width in em

HAND = ".hand{transform:rotate(var(--a));animation:hand linear infinite}@keyframes hand{from{transform:rotate(var(--a))}to{transform:rotate(calc(var(--a) + 360deg))}}"
# not the real time
CLOCK = ('<circle r="19"/><path d="M0-15v2M0 13v2M-15 0h2M13 0h2" stroke="var(--muted)"/>'
         '<path class="hand" style="--a:300deg;animation-duration:144s" d="M0 0V-8" stroke="var(--text)" stroke-width="3"/>'
         '<path class="hand" style="--a:60deg;animation-duration:12s" d="M0 0V-12" stroke="var(--text)" stroke-width="2"/>')
BUBBLES = '<path d="M-2 6H-12L-17 11V6H-20V-19H4V-13M-2-9H20V14H16V19L11 14H-2Z"/><path d="M-14-12H-2M-14-6H-7M-14 0H-7M4-2H14M4 4H14" stroke="var(--text)"/>'
CAP = '<path d="M-21-5L0-14L21-5L0 4Z"/><path d="M-12 0V10Q0 17 12 10V0"/><path d="M21-5V8" stroke="var(--text)"/>'
COMMITS = '<path d="M-10-9V9M10-3Q10 4-10 5" stroke="var(--text)"/><circle cx="-10" cy="-14" r="5"/><circle cx="-10" cy="14" r="5"/><circle cx="10" cy="-8" r="5"/>'


def font(letters):
    """Font subset as a data URL."""
    f = TTFont(FONT, recalcTimestamp=False)
    s = subset.Subsetter(subset.Options(layout_features=[]))  # no ligatures
    s.populate(text=letters)
    s.subset(f)
    f.flavor = "woff"
    buf = io.BytesIO()
    f.save(buf)
    return "data:font/woff;base64," + base64.b64encode(buf.getvalue()).decode()


def svg(name, w, h, label, body, css=""):
    """Writes the dark and light SVG. No width = full page width."""
    size = f'width="{w}" height="{h}" viewBox="0 0 {w} {h}"' if w else f'width="100%" height="{h}"'
    # only embed the glyphs we need
    face = font(html.unescape(re.sub(r"<[^>]*>", "", body)))
    for folder, colours in THEMES.items():
        variables = "".join(f"--{key}:{colour};" for key, colour in colours.items())
        (folder / f"{name}.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" {size} role="img" aria-label="{html.escape(label)}">
<style>
svg{{{variables}}}
@font-face{{font-family:C;src:url({face});font-weight:200 700}}
text{{font-family:C,monospace;font-size:14px;fill:var(--text);white-space:pre}}
.a{{fill:var(--accent)}} .s{{fill:var(--muted)}} .b{{font-weight:600}} .c{{text-anchor:middle}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
{body}
</svg>''')


def text(x, y, content, cls="", size=14):
    return f'<text class="{cls}" x="{x}" y="{y}" style="font-size:{size}px">{html.escape(content)}</text>'


def box(w, h, fill="surface"):
    return f'<rect x="{PAD + .5}" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="var(--{fill})" stroke="var(--border)"/>'


def button(name, label, fill="surface", colour="text"):
    w = round(len(label) * 14 * ADVANCE) + 36
    svg(f"btn-{name}", w + PAD, 40, label, box(w, 40, fill)
        + f'<text class="c b" x="{PAD + w / 2}" y="25" style="fill:var(--{colour})">{label}</text>')


def banner():
    svg("b-banner", 480, 236, f"Alex Jonker. {' '.join(ABOUT)} {', '.join(STACK)}",
        f'<text class="b" x="{PAD - 2}" y="70" style="font-size:58px;letter-spacing:-.04em">Alex Jonker<tspan class="a">.</tspan></text>'
        + "".join(text(PAD, 120 + i * 26, line, "s", 17) for i, line in enumerate(ABOUT)) + text(PAD, 216, " · ".join(STACK), "a"))


def terminal():
    w, h, x = 402, 254, PAD + 20
    body = box(w, h) + f'<path d="M{PAD} 34.5h{w}" stroke="var(--border)"/>' + text(x, 22, "foot", "s", 13)
    body += f'<text x="{x}" y="62">[<tspan class="a">alex</tspan>@portfolio<tspan class="a"> ~</tspan>]$ fetch</text>'
    for i, (key, value) in enumerate(FETCH.items()):
        y = 86 + i * 23
        body += text(x, y, key, "a") + text(x + 11 * 14 * ADVANCE, y, value)
    svg("b-terminal", w + 2 * PAD, h, ", ".join(f"{key}: {value}" for key, value in FETCH.items()), body)


def header(name, label):
    """Full width, otherwise the text gets tiny on phones."""
    svg(f"b-h-{name}", None, 72, label, text(PAD, 52, label, "b", 24))


def facts(rows):
    body = ""
    for i, (label, value, icon) in enumerate(rows):
        y = i * 64
        body += (f'<g transform="translate({PAD + 22} {31 + y})" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">{icon}</g>'
                 + text(PAD + 66, 25 + y, label, "s", 13) + text(PAD + 66, 46 + y, value, "", 15))
    svg("b-facts", 418, len(rows) * 64 + 16, ", ".join(f"{label}: {value}" for label, value, _ in rows), body, HAND)


def card(name, about, tags):
    lines = textwrap.wrap(about, 42, break_on_hyphens=False)
    assert len(lines) <= 2, f"{name}'s text is too long for its card"
    svg(f"b-{name}", 402 + 2 * PAD, 176, f"{name}: {about}",
        box(402, 164) + text(PAD + 28, 44, name, "a b", 18)
        + "".join(text(PAD + 28, 76 + i * 21, line) for i, line in enumerate(lines)) + text(PAD + 28, 134, " · ".join(tags), "s", 13))


def commits():
    headers = {"User-Agent": "readme-stats"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"https://api.github.com/search/commits?q=author:{USER}&per_page=1", headers=headers)
    with urllib.request.urlopen(request, timeout=20) as answer:
        return json.load(answer)["total_count"]


commit_count = commits()  # keep this first, if it fails the old SVGs are still there
(OUT / "light").mkdir(parents=True, exist_ok=True)
for old in OUT.rglob("*.svg"):
    old.unlink()

banner()
button("portfolio", "Portfolio", "accent", "surface")
button("email", "E-Mail")
button("matrix", "Matrix")
button("linkedin", "LinkedIn")
header("projects", "Projects")
card("nowa-dash", "A Raspberry Pi dashboard for my Miata, with Android Auto and music.", ["Rust", "Slint", "Alpine Linux"])
card("xrooster", "A Flutter app for viewing your school schedule from MyX, made with a friend.", ["Flutter", "Dart", "Android"])
card("homelab", "My own Proxmox server, to replace as many big-corp services as I can.", ["Proxmox", "Docker", "Linux"])
card("tidawnloader", "A self-hosted music downloader for Tidal. I have stopped working on it for now.", ["C#", "Blazor", "Docker"])
header("about", "About me")
facts([("Languages", "Dutch and English", BUBBLES), ("Timezone", "Amsterdam (CET/CEST)", CLOCK),
       ("Studying", "Software Developer, Talland College", CAP), ("Commits", f"{commit_count:,} on GitHub", COMMITS)])
terminal()