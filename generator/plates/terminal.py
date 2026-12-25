"""Boot log: the profile printed as a shell session.

The same facts the other plates draw — who you are, how many repositories are
public, which languages carry them, what the year contributed — typed out one
line at a time in the committed monospace family, ending on a cursor still
blinking after the last command ran. On a transparent palette the session
happens on whatever page it is viewed from.
"""

from __future__ import annotations

from generator import model
from generator.motion import Motion
from generator.svg import frame, num
from generator.typeset import Typesetter, measure, split_line, wrap

BANNER = "# boot log · regenerated every twelve hours"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
CMD_SIZE = 15            # commands, in ink
OUT_SIZE = 14            # their output, muted
SMALL = 12.5             # comments, percentages, the banner
BAR_H = 9
BLINK = (".cur{animation:blink 1.1s steps(1,end) infinite}"
         "@keyframes blink{0%,49%{opacity:1}50%,99%{opacity:.18}100%{opacity:1}}")


def render(snap, config: dict, theme, mobile: bool = False, motion: bool = True) -> str:
    mo, ts = Motion(motion), Typesetter()
    width = 390 if mobile else 850
    margin = 24 if mobile else 44
    indent = margin + (10 if mobile else 16)
    name = str(config["profile"].get("name") or snap.login)
    slogan = str(config["profile"].get("tagline") or "")

    repos = model.visible_repos(snap, config)
    exclude = config["languages"]["exclude"]
    shares = model.language_shares(snap, exclude, 2 if mobile else 4)
    series = None if mobile else model.weekly_series(snap)     # phones get the short session

    step = 26 if mobile else 30
    body: list = []
    state = {"y": 26.0 if mobile else 30.0, "delay": 0.35}

    def emit(markup: str) -> None:
        body.append(f'<g{mo.cls("soft", delay=state["delay"])}>{markup}</g>')
        state["y"] += step
        state["delay"] += 0.22

    def command(text: str) -> None:
        y = state["y"]
        emit(ts.line(margin, y, "$ ", CMD_SIZE, theme.faint, "regular")
             + ts.line(margin + measure("$ ", CMD_SIZE, "regular"), y, text, CMD_SIZE, theme.ink, "regular"))

    def output(text: str) -> None:
        emit(ts.line(indent, state["y"], text, OUT_SIZE, theme.mute, "regular"))

    def note(text: str) -> None:
        emit(ts.line(indent, state["y"], text, SMALL, theme.faint, "italic"))

    emit(ts.line(margin, state["y"], BANNER, SMALL, theme.faint, "italic"))
    command("whoami")
    who = f"{name} — {slogan}" if slogan else name
    room = width - indent - margin
    if measure(who, OUT_SIZE, "regular") > room:
        who = wrap(f"{name} — {slogan}", OUT_SIZE, "regular", room, max_lines=1)[0]
    # the operator of a "> Minimalism" keeps the colour of stars pushed this month
    emit(split_line(ts, indent, state["y"], who, OUT_SIZE, theme.mute, "regular", ">", theme.now))

    langs = model.language_shares(snap, exclude, 20)
    command("ls ~/code | wc -l")
    output(f"{len(repos)} public repositories across {len(langs)} languages" if not mobile
           else f"{len(repos)} public repositories")

    if series:
        values, dates, total, peak = series
        day = dates[peak]
        note(f"# best week: {values[peak]} contributions ({MONTHS[day.month - 1]} {day.year})")

    if shares:
        command("tokei ~/code --sort percent | head -4" if not mobile else "tokei | head -2")
        bar_x = indent + (74 if mobile else 96)
        zone = width - margin - bar_x - (44 if mobile else 52)
        for index, (lang, percent) in enumerate(shares):
            y = state["y"]
            colour = theme.ramp[min(index, len(theme.ramp) - 1)]
            bar_w = percent / 100 * zone
            emit(ts.line(indent, y, lang, OUT_SIZE, theme.mute, "regular")
                 + f'<rect x="{num(bar_x)}" y="{num(y - BAR_H + 2)}" width="{num(bar_w)}" height="{BAR_H}"'
                   f' rx="2" fill="{colour}"/>'
                 + ts.line(bar_x + bar_w + 8, y, f"{percent:.0f}%", SMALL, theme.faint))

    if motion:
        mo.define("cur", BLINK)
    y = state["y"]
    body.append(ts.line(margin, y, "$ ", CMD_SIZE, theme.faint, "regular")
                + f'<rect x="{num(margin + measure("$ ", CMD_SIZE, "regular") + 3)}" '
                  f'y="{num(y - 12)}" width="9" height="17" fill="{theme.ink}"{mo.cls("cur")}/>')

    top = [f"{lang} {percent:.0f}%" for lang, percent in shares[:3]]
    desc = f"Boot log of a shell session on GitHub's data: {len(repos)} public repositories"
    if top:
        desc += ", the largest of them written as bars: " + ", ".join(top)
    if series:
        desc += f". {series[2]} contributions in the last year."
    height = int(state["y"] + 9)          # the cursor's box bottom plus a breath
    return frame(theme, width, height, "".join(body), "Boot log", desc, ts.defs(), mo)