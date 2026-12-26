"""Colours, skins and the rule for which pane gets which card. No iTerm2 needed here."""

SKINS = ("system", "light", "dark", "othello", "inverse")

DARK = {
    "frame": "#14171d", "card": "#1a1e26", "low": "#0d0f14", "high": "#252b36", "edge": "#2b303a",
    "text": "#f1f5f9", "accent": "#00f0ff", "on_accent": "#14171d", "select": "#1f4a5c",
    "ansi": ("#252b36 #fb7185 #34d399 #fbbf24 #3b82f6 #c084fc #00f0ff #a3b1c6 "
             "#8391a7 #fda4af #6ee7b7 #fcd34d #60a5fa #d8b4fe #67e8f9 #f1f5f9").split(),
}
LIGHT = {
    "frame": "#e6ebf2", "card": "#e6ebf2", "low": "#c2c9d4", "high": "#ffffff", "edge": "#cfd7e3",
    "text": "#0f172a", "accent": "#0e7490", "on_accent": "#e6ebf2", "select": "#b5d5e0",
    "ansi": ("#0f172a #be123c #047857 #92400e #1d4ed8 #7e22ce #0e7490 #8391a7 "
             "#526071 #9f1239 #065f46 #78350f #1e40af #6b21a8 #155e75 #3f4d63").split(),
}
PALETTES = {"dark": DARK, "light": LIGHT}


def other(theme):
    return "light" if theme == "dark" else "dark"


def look(skin, system, position):
    """(frame, card) theme of the pane at `position` when macOS is in `system`."""
    if skin in ("light", "dark"):
        return skin, skin
    if skin in ("othello", "inverse"):
        first = "dark" if skin == "othello" else "light"
        return other(first), first if position % 2 == 0 else other(first)
    return system, system


def toggle(skin, system):
    """The skin after pressing the light/dark toggle."""
    return other(skin if skin in ("light", "dark") else system)


def toggle_othello(skin):
    return "inverse" if skin == "othello" else "othello"


def positions(node, start=0):
    """Yield (pane, position) for a tree of splits, so that neighbours in a split differ."""
    children = getattr(node, "children", None)
    if children is None:
        yield node, start
        return
    for i, child in enumerate(children):
        yield from positions(child, start + i)


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _colour(colour, alpha=1.0):
    r, g, b = (v / 255 for v in rgb(colour))
    return {"Red Component": r, "Green Component": g, "Blue Component": b,
            "Alpha Component": alpha, "Color Space": "sRGB"}


def _keys(theme, suffix, frame):
    p = PALETTES[theme]
    named = {"Background": p["card"], "Foreground": p["text"], "Bold": p["text"], "Link": p["accent"],
             "Cursor": p["accent"], "Cursor Text": p["on_accent"], "Selection": p["select"],
             "Selected Text": p["text"], "Cursor Guide": p["high"], "Tab": PALETTES[frame]["frame"]}
    out = {f"{k} Color{suffix}": _colour(v) for k, v in named.items()}
    out[f"Badge Color{suffix}"] = _colour(p["accent"], 0.35)
    out.update({f"Ansi {i} Color{suffix}": _colour(v) for i, v in enumerate(p["ansi"])})
    out[f"Use Tab Color{suffix}"] = True
    out[f"Use Selected Text Color{suffix}"] = True
    return out


def colours(card=None, frame=None):
    """iTerm2 profile keys. A fixed `card` theme ignores macOS; None follows it. The title bar takes the frame."""
    out = {"Use Separate Colors for Light and Dark Mode": True}
    for suffix, theme in (("", "dark"), (" (Dark)", "dark"), (" (Light)", "light")):
        out.update(_keys(card or theme, suffix, frame or card or theme))
    return out


def title(label, sent):
    """The title a program sent, if iTerm2's Claude toolbar replaced it with its own label."""
    if label == "Chat" and sent and sent != label:
        return sent.replace("\\", "/")  # iTerm2 evaluates \(...) in a name
    return None


TITLE = 22  # height of a pane's title bar, in points
TOOLBAR = 40  # height of iTerm2's Claude toolbar


def bars(height, rows, pixels, margin, titled):
    """Points taken by the bars above the text, from the space the rows and margins leave over."""
    top = TITLE if titled else 0
    if rows and pixels:
        points = pixels / (2 if pixels > height else 1)
        left = height - points - 2 * margin - top
        if left >= max(TOOLBAR, points / rows):  # less than a row is only what did not fit
            top += TOOLBAR
    return top
