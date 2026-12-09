"""Render glue (not a TDD seam, spec §7): generated docs from the declared
content (progress.yaml), the scraped signals (visuals.json) and the hand-written
now.md.

The public site now opens as an editorial garden: one generated tree per
repository (height = declared progress, canopy = status, gold fruit = shipped
work), a flat Medium-style index, and a quiet reading page per project. Every
tree and its story hero share one unique ``view-transition-name`` so a native
cross-document View Transition carries the art from the garden into the story.
All declared text is escaped; the SVG is small and static, and the page reads
without JavaScript.
"""

from __future__ import annotations

import hashlib
import html
import math
from collections.abc import Mapping

from web_portfolio.progress import Capability, NowEntry, Progress, Project, Topic

_SPARK_WIDTH, _SPARK_HEIGHT = 140, 32
_TOPIC_HUES = (214, 152, 282, 26, 190, 330)

# Garden prose labels: height is declared progress, gold fruit is shipped work.
# The captain asked for shipped work to read "Hibernating" (was "Fruiting").
GARDEN_STATUS_LABELS: dict[str, str] = {
    "active": "Growing",
    "shipped": "Hibernating",
    "resting": "Resting",
    "shipped-resting": "Hibernating · resting",
}

# Per-project fruit motif, drawn in the canopy and in the index thumbnail.
_FRUIT_MOTIFS: dict[str, str] = {
    "data-agent": "coin",
    "lovebird": "heart",
    "servicenow-ticket-intel": "ticket",
    "ai-perception-analysis": "eye",
    "cnn-glyph-classification": "diamond",
    "pc-claim-intake-api": "ticket",
}
_FRUIT_CYCLE = ("coin", "heart", "ticket", "eye", "diamond")

_CANOPY = {
    "active": "#2f7d32",
    "shipped": "#1a7a2e",
    "resting": "#7c8a5a",
}
_TRUNK = "#7a5a3a"
_GOLD = "#e8a33d"


def esc(text: object) -> str:
    return html.escape(str(text if text is not None else ""), quote=False)


def esc_attr(text: object) -> str:
    return html.escape(str(text if text is not None else ""), quote=True)


def garden_status(project: Project) -> str:
    return GARDEN_STATUS_LABELS.get(project.status, project.status_label)


def fruit_motif(project: Project) -> str:
    if project.slug in _FRUIT_MOTIFS:
        return _FRUIT_MOTIFS[project.slug]
    digest = hashlib.sha1(project.slug.encode("utf-8")).digest()
    return _FRUIT_CYCLE[digest[0] % len(_FRUIT_CYCLE)]


def topic_hue(progress: Progress, topic_id: str) -> int:
    for index, topic in enumerate(progress.topics):
        if topic.id == topic_id:
            return _TOPIC_HUES[index % len(_TOPIC_HUES)]
    return _TOPIC_HUES[0]


def topic_chip(progress: Progress, topic_id: str) -> str:
    topic = progress.topic(topic_id)
    hue = topic_hue(progress, topic_id)
    return f'<span class="pf-topic-chip" style="--pf-topic-hue: {hue}">{esc(topic.name)}</span>'


def _dot_colour(project: Project) -> str:
    if project.status.startswith("shipped"):
        return _GOLD
    if project.status == "active":
        return _CANOPY["active"]
    return _CANOPY["resting"]


# --------------------------------------------------------------------------- #
# Deterministic tree geometry
# --------------------------------------------------------------------------- #
def _hasher(project: Project):
    digest = hashlib.sha1(project.slug.encode("utf-8")).digest()

    def rand(index: int) -> float:
        return digest[index % len(digest)] / 255.0

    return rand


def tree_geometry(project: Project, index: int, count: int) -> dict:
    """Geometry shared by the garden tree and its story hero.

    Height is the declared percent; canopy mass/colour come from status; every
    other placement is a deterministic jitter from sha1(slug), so the garden
    looks planted but is identical on every build.
    """
    rand = _hasher(project)
    n = max(count, 1)
    left, span = 175.0, 900.0
    step = span / (n - 1) if n > 1 else 0.0
    x = left + index * step + (rand(0) - 0.5) * 26.0
    base = 500.0 + (rand(1) - 0.5) * 20.0
    height = 96.0 + 1.5 * project.percent + (rand(2) - 0.5) * 12.0
    height = max(72.0, min(250.0, height))
    top = base - height
    trunk = 4.2 + height * 0.014 + (rand(3) - 0.5) * 1.4
    cr = 30.0 + height * 0.075 + (rand(4) - 0.5) * 3.0
    canopy_cy = top + cr * 0.55

    blob_count = {"active": 5, "shipped": 6, "resting": 4}[
        "active" if project.status == "active" else ("shipped" if project.status.startswith("shipped") else "resting")
    ]
    blobs: list[dict] = []
    for k in range(blob_count):
        angle = 2 * math.pi * k / blob_count + (rand(10) - 0.5) * 0.7
        dist = cr * (0.38 + 0.22 * rand(20 + k))
        blobs.append(
            {
                "cx": x + math.cos(angle) * dist,
                "cy": canopy_cy + math.sin(angle) * dist * 0.72,
                "rx": cr * (0.60 + 0.16 * rand(30 + k)),
                "ry": cr * (0.52 + 0.16 * rand(40 + k)),
                "rot": (rand(50 + k) - 0.5) * 34.0,
            }
        )

    fruit_count = 6 if project.status.startswith("shipped") else 0

    fruits: list[dict] = []
    ring = cr * 0.54
    ring_start = rand(70) * 2 * math.pi
    for k in range(fruit_count):
        angle = ring_start + 2 * math.pi * k / max(fruit_count, 1)
        fruits.append(
            {
                "x": x + math.cos(angle) * ring,
                "y": canopy_cy + math.sin(angle) * ring * 0.86,
                "s": 4.1 + rand(80 + k) * 1.3,
            }
        )

    return {
        "x": x,
        "base": base,
        "top": top,
        "h": height,
        "trunk": trunk,
        "cr": cr,
        "cy": canopy_cy,
        "blobs": blobs,
        "fruits": fruits,
        "fruit": fruit_motif(project),
        "canopy": _CANOPY["active" if project.status == "active" else ("shipped" if project.status.startswith("shipped") else "resting")],
    }


def _fruit_shape(shape: str, x: float, y: float, s: float, colour: str) -> str:
    if shape == "coin":
        return (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s:.1f}" fill="{colour}"/>'
            f'<path d="M{x:.1f} {y - s * .45:.1f} v{s * .9:.1f}" stroke="#f7f4ed" stroke-width="1.1" opacity=".8"/>'
        )
    if shape == "heart":
        return (
            f'<path d="M{x:.1f} {y + s * .55:.1f} C{x - s * 1.1:.1f} {y - s * .15:.1f} '
            f'{x - s * .5:.1f} {y - s * .95:.1f} {x:.1f} {y - s * .35:.1f} '
            f'C{x + s * .5:.1f} {y - s * .95:.1f} {x + s * 1.1:.1f} {y - s * .15:.1f} '
            f'{x:.1f} {y + s * .55:.1f} Z" fill="{colour}"/>'
        )
    if shape == "ticket":
        return (
            f'<rect x="{x - s:.1f}" y="{y - s * .62:.1f}" width="{s * 2:.1f}" height="{s * 1.24:.1f}" '
            f'rx="{s * .3:.1f}" fill="{colour}"/>'
            f'<path d="M{x - s * .35:.1f} {y - s * .62:.1f} v{s * 1.24:.1f}" '
            f'stroke="#f7f4ed" stroke-width="1" stroke-dasharray="1.4 1.6" opacity=".8"/>'
        )
    if shape == "eye":
        return (
            f'<path d="M{x - s:.1f} {y:.1f} Q{x:.1f} {y - s * .95:.1f} {x + s:.1f} {y:.1f} '
            f'Q{x:.1f} {y + s * .95:.1f} {x - s:.1f} {y:.1f} Z" fill="{colour}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s * .34:.1f}" fill="#f7f4ed"/>'
        )
    # diamond
    return (
        f'<path d="M{x:.1f} {y - s:.1f} L{x + s * .75:.1f} {y:.1f} '
        f'L{x:.1f} {y + s:.1f} L{x - s * .75:.1f} {y:.1f} Z" fill="{colour}"/>'
    )


def _tree_group(geo: dict, project: Project, *, with_label: bool = False) -> str:
    fruit_colour = _GOLD
    shadow = (
        f'<ellipse cx="{geo["x"]:.1f}" cy="{geo["base"] + 2:.1f}" '
        f'rx="{max(16.0, geo["cr"] * .8):.1f}" ry="5" fill="#6b7a4a" opacity=".18"/>'
    )
    trunk = (
        f'<path d="M{geo["x"] - geo["trunk"] / 2:.1f} {geo["base"]:.1f} '
        f'L{geo["x"] - geo["trunk"] * .22:.1f} {geo["top"] + geo["cr"] * .7:.1f} '
        f'L{geo["x"] + geo["trunk"] * .18:.1f} {geo["top"] + geo["cr"] * .7:.1f} '
        f'L{geo["x"] + geo["trunk"] / 2:.1f} {geo["base"]:.1f} Z" fill="{_TRUNK}"/>'
        f'<path d="M{geo["x"] - 1:.1f} {geo["base"] - geo["h"] * .35:.1f} '
        f'l-{geo["cr"] * .55:.1f} -{geo["cr"] * .5:.1f}" stroke="{_TRUNK}" '
        f'stroke-width="{geo["trunk"] * .5:.1f}" stroke-linecap="round"/>'
        f'<path d="M{geo["x"] + 1:.1f} {geo["base"] - geo["h"] * .5:.1f} '
        f'l{geo["cr"] * .55:.1f} -{geo["cr"] * .45:.1f}" stroke="{_TRUNK}" '
        f'stroke-width="{geo["trunk"] * .45:.1f}" stroke-linecap="round"/>'
    )
    blobs = "".join(
        f'<ellipse cx="{b["cx"]:.1f}" cy="{b["cy"]:.1f}" rx="{b["rx"]:.1f}" ry="{b["ry"]:.1f}" '
        f'transform="rotate({b["rot"]:.1f} {b["cx"]:.1f} {b["cy"]:.1f})" fill="{geo["canopy"]}"/>'
        for b in geo["blobs"]
    )
    highlight = (
        f'<ellipse cx="{geo["x"] - geo["cr"] * .34:.1f}" cy="{geo["top"] + geo["cr"] * .28:.1f}" '
        f'rx="{geo["cr"] * .42:.1f}" ry="{geo["cr"] * .3:.1f}" fill="#ffffff" opacity=".12"/>'
    )
    fruits = "".join(
        _fruit_shape(geo["fruit"], f["x"], f["y"], f["s"], fruit_colour) for f in geo["fruits"]
    )
    label = ""
    if with_label:
        label = (
            f'<text class="pf-tree-label" x="{geo["x"]:.1f}" y="{geo["base"] + 26:.1f}" '
            f'text-anchor="middle">{esc(project.repo_name)}</text>'
        )
    return (
        f"{shadow}{trunk}"
        f'<g class="pf-canopy">{blobs}{highlight}{fruits}</g>'
        f"{label}"
    )


# --------------------------------------------------------------------------- #
# The garden scene
# --------------------------------------------------------------------------- #
def _scene_furniture() -> str:
    return (
        '<defs>'
        '<linearGradient id="pfSky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="var(--pf-paper-3)"/>'
        '<stop offset="1" stop-color="var(--pf-sage-2)"/></linearGradient>'
        '<linearGradient id="pfHillBack" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="var(--pf-hill-back-1)"/>'
        '<stop offset="1" stop-color="var(--pf-hill-back-2)"/></linearGradient>'
        '<linearGradient id="pfHillMid" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="var(--pf-hill-mid-1)"/>'
        '<stop offset="1" stop-color="var(--pf-hill-mid-2)"/></linearGradient>'
        '<linearGradient id="pfGround" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="var(--pf-ground-1)"/>'
        '<stop offset="1" stop-color="var(--pf-ground-2)"/></linearGradient>'
        "</defs>"
        '<rect width="1200" height="600" fill="url(#pfSky)"/>'
        '<circle cx="992" cy="112" r="66" fill="var(--pf-sun)" opacity=".8"/>'
        '<circle cx="992" cy="112" r="92" fill="none" stroke="var(--pf-sun-ring)" stroke-width="1" opacity=".6"/>'
        '<path d="M0 404 C160 352 300 372 452 392 C610 413 748 350 920 366 C1050 378 1130 402 1200 392 V600 H0 Z" fill="url(#pfHillBack)"/>'
        '<path d="M0 452 C170 408 320 432 470 446 C640 462 780 414 940 424 C1070 432 1140 452 1200 446 V600 H0 Z" fill="url(#pfHillMid)"/>'
        '<path d="M0 508 C180 478 340 500 500 512 C690 526 840 486 1000 496 C1110 503 1160 512 1200 508 V600 H0 Z" fill="url(#pfGround)"/>'
        '<g stroke="#ffffff" stroke-width="1" opacity=".55" fill="none">'
        '<path d="M760 96 L838 64 L906 120 L984 74 L1058 118"/>'
        '<path d="M906 120 L884 186 L946 214"/></g>'
        '<g fill="#ffffff" opacity=".8">'
        '<path class="pf-firefly" d="M838 58 l2 6 6 2 -6 2 -2 6 -2-6 -6-2 6-2z"/>'
        '<path class="pf-firefly" d="M984 68 l1.6 5 5 1.6 -5 1.6 -1.6 5 -1.6-5 -5-1.6 5-1.6z"/>'
        '<path class="pf-firefly" d="M1128 158 l1.6 5 5 1.6 -5 1.6 -1.6 5 -1.6-5 -5-1.6 5-1.6z"/>'
        '<circle class="pf-firefly" cx="892" cy="196" r="2"/>'
        '<circle class="pf-firefly" cx="1042" cy="206" r="1.7"/></g>'
        '<g stroke="#4f5a3f" stroke-width="1.7" fill="none" stroke-linecap="round" opacity=".55">'
        '<path d="M700 148 q7 -6 14 0 q7 -6 14 0"/>'
        '<path d="M746 170 q5 -4 10 0 q5 -4 10 0"/></g>'
        '<g fill="#f7f4ed" opacity=".9">'
        '<g transform="translate(300 470) scale(.9)">'
        '<circle r="3.1" cx="0" cy="-7"/><circle r="3.1" cx="6.7" cy="-2.2"/>'
        '<circle r="3.1" cx="4.1" cy="5.7"/><circle r="3.1" cx="-4.1" cy="5.7"/>'
        '<circle r="3.1" cx="-6.7" cy="-2.2"/><circle r="2" fill="#e8a33d"/></g>'
        '<g transform="translate(948 500) scale(.8)">'
        '<circle r="3.1" cx="0" cy="-7"/><circle r="3.1" cx="6.7" cy="-2.2"/>'
        '<circle r="3.1" cx="4.1" cy="5.7"/><circle r="3.1" cx="-4.1" cy="5.7"/>'
        '<circle r="3.1" cx="-6.7" cy="-2.2"/><circle r="2" fill="#e8a33d"/></g>'
        '<g transform="translate(690 522) scale(.72)">'
        '<circle r="3.1" cx="0" cy="-7"/><circle r="3.1" cx="6.7" cy="-2.2"/>'
        '<circle r="3.1" cx="4.1" cy="5.7"/><circle r="3.1" cx="-4.1" cy="5.7"/>'
        '<circle r="3.1" cx="-6.7" cy="-2.2"/><circle r="2" fill="#e8a33d"/></g></g>'
        '<g stroke="#6f8f57" stroke-width="1.6" stroke-linecap="round" opacity=".55">'
        '<path d="M60 528 q4 -12 8 0 M68 528 q3 -9 7 0"/>'
        '<path d="M220 540 q4 -11 8 0 M228 540 q3 -8 7 0"/>'
        '<path d="M500 546 q4 -12 8 0 M508 546 q3 -9 7 0"/>'
        '<path d="M760 544 q4 -11 8 0 M768 544 q3 -8 7 0"/>'
        '<path d="M1100 536 q4 -12 8 0 M1108 536 q3 -9 7 0"/></g>'
        '<g id="pfFarmer">'
        '<ellipse cx="104" cy="516" rx="30" ry="6" fill="#6b7a4a" opacity=".18"/>'
        '<path d="M158 516 V484" stroke="#7a5a3a" stroke-width="3" stroke-linecap="round"/>'
        '<g class="pf-canopy"><ellipse cx="152" cy="478" rx="12" ry="9" fill="#7fae5f"/>'
        '<ellipse cx="166" cy="482" rx="10" ry="8" fill="#6f9f51"/></g>'
        '<path d="M140 518 q18 -6 36 0" stroke="#7a5a3a" stroke-width="2" fill="none" opacity=".5"/>'
        '<path d="M104 452 q-10 4 -11 24 l-2 36 q0 5 5 5 q4 0 5 -5 l3 -25 l2 25 q0 5 5 5 q5 0 5 -5 l-2 -38 q0 -18 -10 -22z" fill="#3f4a39"/>'
        '<circle cx="104" cy="438" r="12" fill="#e4c9a2"/>'
        '<path d="M86 432 q18 -12 36 0 l-4 -7 q-14 -10 -28 0z" fill="#8a6a3f"/>'
        '<path d="M82 432 h44" stroke="#8a6a3f" stroke-width="3" stroke-linecap="round"/>'
        '<path d="M113 460 q18 -8 26 4" stroke="#3f4a39" stroke-width="6" fill="none" stroke-linecap="round"/>'
        '<g stroke="#6b6b5a" stroke-width="2.4" fill="#b9b08f">'
        '<rect x="136" y="462" width="18" height="14" rx="3"/>'
        '<path d="M154 466 l8 5" fill="none"/><path d="M144 462 q0 -7 6 -7" fill="none"/></g>'
        '<path d="M98 517 h13 M105 517 h12" stroke="#3f4a39" stroke-width="5" stroke-linecap="round"/>'
        "</g>"
    )


def render_garden_scene(progress: Progress) -> str:
    count = len(progress.projects)
    trees: list[str] = []
    for index, project in enumerate(progress.projects):
        geo = tree_geometry(project, index, count)
        status = garden_status(project)
        label = (
            f"{project.repo_name}: {status}, {project.percent} percent declared progress. "
            "Read the story."
        )
        trees.append(
            f'<a class="pf-tree" href="/projects/{esc_attr(project.slug)}/" '
            f'data-project="{esc_attr(project.slug)}" style="--i:{index};--k:{index}" '
            f'aria-label="{esc_attr(label)}">'
            f'<g class="pf-tree-art" style="view-transition-name: vt-{esc_attr(project.slug)}">'
            f"{_tree_group(geo, project, with_label=True)}</g></a>"
        )
    scene = (
        f'<svg class="pf-scene" viewBox="0 0 1200 600" role="group" '
        f'aria-labelledby="pf-garden-title" aria-describedby="pf-garden-desc">'
        f'<title id="pf-garden-title">A hand-drawn garden where each repository is one tree</title>'
        f'<desc id="pf-garden-desc">A farmer stands beside a young sapling. '
        f'{count} trees grow along a soft green hill, their height set by each project\'s '
        f'declared progress. Trees that have shipped carry gold fruit and read as hibernating.</desc>'
        f"{_scene_furniture()}{''.join(trees)}</svg>"
    )
    keys = (
        '<span class="pf-keys">'
        '<span><span class="pf-swatch pf-swatch-grow"></span>growing</span>'
        '<span><span class="pf-swatch pf-swatch-fruit"></span>hibernating</span>'
        '<span><span class="pf-swatch pf-swatch-rest"></span>resting</span>'
        "</span>"
    )
    return (
        '<figure class="pf-garden" style="margin-left:auto;margin-right:auto">'
        f'<div class="pf-garden-frame">{scene}</div>'
        '<figcaption class="pf-garden-cap">'
        "<span>Every tree is a repository. Height is declared progress; gold fruit is something shipped.</span>"
        f"{keys}</figcaption>"
        "</figure>"
    )


def _hero_svg(project: Project, index: int, count: int) -> str:
    geo = tree_geometry(project, index, count)
    accent = geo["canopy"]
    status = garden_status(project)
    return (
        f'<svg viewBox="0 0 680 420" class="pf-hero-svg" role="img" '
        f'aria-label="{esc_attr(project.repo_name)} as a tree">'
        '<defs><linearGradient id="pfHeroSky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fbf8f0"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity=".16"/>'
        "</linearGradient></defs>"
        '<rect width="680" height="420" fill="url(#pfHeroSky)"/>'
        f'<circle cx="548" cy="96" r="56" fill="{accent}" opacity=".14"/>'
        f'<circle cx="548" cy="96" r="78" fill="none" stroke="{accent}" stroke-width="1" opacity=".3"/>'
        f'<path d="M0 330 C130 300 250 320 360 330 C480 341 580 312 680 322 V420 H0 Z" fill="{accent}" opacity=".2"/>'
        f'<path d="M0 356 C140 334 300 352 420 358 C540 364 620 346 680 350 V420 H0 Z" fill="{accent}" opacity=".3"/>'
        '<g stroke="#ffffff" stroke-width="1" fill="none" opacity=".5">'
        '<path d="M80 76 L150 50 L210 92 L286 58 L352 96"/></g>'
        '<g fill="#ffffff" opacity=".8">'
        '<path class="pf-firefly" d="M150 44 l2 6 6 2 -6 2 -2 6 -2-6 -6-2 6-2z"/>'
        '<path class="pf-firefly" d="M352 90 l1.6 5 5 1.6 -5 1.6 -1.6 5 -1.6-5 -5-1.6 5-1.6z"/></g>'
        f'<g transform="translate(340 356) scale(1.28) translate({-geo["x"]:.1f} {-geo["base"]:.1f})">'
        f"{_tree_group(geo, project)}</g>"
        f'<text x="34" y="388" fill="var(--pf-ink-2)" font-family="Inter,system-ui,sans-serif" '
        f'font-size="12" letter-spacing="1.6">{esc(project.repo_name.upper())}</text>'
        f'<text x="646" y="388" text-anchor="end" fill="var(--pf-ink-2)" '
        f'font-family="Inter,system-ui,sans-serif" font-size="12">'
        f"{project.percent}% · {esc(status)}</text>"
        "</svg>"
    )


def _thumb_svg(project: Project) -> str:
    accent = _CANOPY["active"] if project.status == "active" else (
        _CANOPY["shipped"] if project.status.startswith("shipped") else _CANOPY["resting"]
    )
    motif = (
        _fruit_shape(fruit_motif(project), 80.0, 60.0, 6.0, _GOLD)
        if project.status.startswith("shipped")
        else ""
    )
    return (
        '<svg viewBox="0 0 160 107" aria-hidden="true" focusable="false">'
        f'<rect width="160" height="107" rx="6" fill="{accent}" opacity=".12"/>'
        '<path d="M80 96 V54" stroke="#7a5a3a" stroke-width="4" stroke-linecap="round"/>'
        f'<ellipse cx="80" cy="48" rx="27" ry="21" fill="{accent}"/>'
        f'<ellipse cx="63" cy="53" rx="17" ry="14" fill="{accent}"/>'
        f'<ellipse cx="97" cy="53" rx="16" ry="13" fill="{accent}"/>'
        f"{motif}</svg>"
    )


# --------------------------------------------------------------------------- #
# Flat editorial index + story links
# --------------------------------------------------------------------------- #
def _row_meta(entry: Mapping, project: Project) -> str:
    pushed = entry.get("pushed_at")
    pushed_text = esc(str(pushed)[:10]) if pushed else "—"
    commits = entry.get("commits_4w")
    commits_text = "no commit data yet" if commits is None else f"{commits} commits / 4w"
    return (
        f'<span class="pf-dot" style="background:{_dot_colour(project)}"></span>'
        f"{esc(garden_status(project))}"
        f'<span class="pf-sep">·</span>{esc(project.since.isoformat()) if project.since else "—"}'
        f'<span class="pf-sep">·</span>{commits_text}'
    )


def render_garden_index(progress: Progress, visuals: Mapping) -> str:
    rows: list[str] = []
    for project in progress.projects:
        entry = _repo_entry(visuals, project)
        rows.append(
            f'<li><a class="pf-row" href="/projects/{esc_attr(project.slug)}/" data-project="{esc_attr(project.slug)}">'
            '<div class="pf-row-copy">'
            f'<div class="pf-row-meta">{_row_meta(entry, project)}</div>'
            f"<h3>{esc(project.repo_name)}</h3>"
            f"<p>{esc(project.description)}</p>"
            '<div class="pf-row-foot">'
            f'<span class="pf-pct">{project.percent}% declared</span>'
            '<span class="pf-read">Read the story <span aria-hidden="true">→</span></span>'
            "</div></div>"
            f'<div class="pf-thumb">{_thumb_svg(project)}</div>'
            "</a></li>"
        )
    count = len(progress.projects)
    return (
        '<section class="pf-index" id="index" aria-labelledby="pf-index-title">'
        '<div class="pf-section-head">'
        '<h2 id="pf-index-title">The garden index</h2>'
        f'<p>The same {count} trees, in reading order. Each one opens as a story, not a card.</p>'
        "</div>"
        f'<ol class="pf-rows">{"".join(rows)}</ol>'
        "</section>"
    )


def _now_strip(now_entries: list[NowEntry]) -> str:
    latest = now_entries[0]
    return (
        '<section class="pf-now" id="now" aria-label="Now">'
        '<div><div class="pf-k">Now</div></div>'
        f"<p>{esc(latest.summary)}</p>"
        f'<div class="pf-date">{esc(latest.date.strftime("%B %Y"))}'
        '<br><a class="pf-textlink" href="/now/">Read the full log →</a></div>'
        "</section>"
    )


# --------------------------------------------------------------------------- #
# Reused signals / expertise helpers
# --------------------------------------------------------------------------- #
def svg_sparkline(week_entries: Mapping[str, object] | list | None) -> str:
    weeks = list(week_entries or [])
    totals = [int(w.get("total") or 0) for w in weeks if isinstance(w, Mapping)] or [0]
    count = len(totals)
    step = _SPARK_WIDTH / max(count - 1, 1)
    peak = max(totals) or 1
    points: list[str] = []
    for index, total in enumerate(totals):
        x = round(index * step, 1)
        y = round(_SPARK_HEIGHT - 3 - (total / peak) * (_SPARK_HEIGHT - 6), 1)
        points.append(f"{x},{y}")
    last_x, last_y = points[-1].split(",")
    return (
        f'<svg class="pf-spark" viewBox="0 0 {_SPARK_WIDTH} {_SPARK_HEIGHT}" '
        f'preserveAspectRatio="none" role="img" aria-label="Commits per week, recent weeks">'
        f'<polyline points="{" ".join(points)}" fill="none" stroke="currentColor" stroke-width="1.5" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="{last_x}" cy="{last_y}" r="2" fill="currentColor" transform="translate(-2,-2)"'
        f"/></svg>"
    )


def language_bars(platform_languages: Mapping[str, int] | None) -> str:
    languages = dict(platform_languages or {})
    if not languages:
        return "<p class='pf-muted'>No language data yet.</p>\n"
    total = sum(languages.values()) or 1
    ordered = sorted(languages.items(), key=lambda item: (-item[1], item[0]))
    top = ordered[:4]
    other_bytes = sum(bytes_count for _, bytes_count in ordered[4:])
    rows: list[str] = []
    for name, byte_count in top:
        percent = round(100 * byte_count / total, 1)
        kilobytes = max(1, round(byte_count / 1000))
        rows.append(
            f'<div class="pf-lang"><span class="pf-lang-name">{esc(name)}</span>'
            f'<span class="pf-lang-track"><span class="pf-lang-fill" style="width: {percent}%"></span></span>'
            f'<span class="pf-lang-note">{percent:.1f}% · {kilobytes}k</span></div>'
        )
    if other_bytes:
        remainder = round(100 * other_bytes / total, 1)
        rows.append(
            f'<div class="pf-lang"><span class="pf-lang-name">other</span>'
            f'<span class="pf-lang-track"></span><span class="pf-lang-note">{remainder:.1f}%</span></div>'
        )
    return '<div class="pf-langs">' + "".join(rows) + "</div>\n"


def chip(project: Project) -> str:
    return f'<span class="pf-chip pf-chip-{esc_attr(project.status)}">{esc(project.status_label)}</span>'


def _repo_entry(visuals: Mapping, project: Project) -> dict:
    entry = (visuals.get("repos") or {}).get(project.repo) or {}
    return entry if isinstance(entry, Mapping) else {}


def _project_meta(entry: Mapping) -> str:
    pushed = entry.get("pushed_at")
    pushed_text = esc(str(pushed)[:10]) if pushed else "—"
    commits = entry.get("commits_4w")
    commits_text = "no data yet" if commits is None else f"{commits} commits (4w)"
    parts = [f"pushed {pushed_text}", commits_text]
    if entry.get("stale"):
        parts.append("signal may be stale")
    return " · ".join(parts)


def _top_languages(entry: Mapping, limit: int = 3) -> list[str]:
    languages = entry.get("platform_languages") or {}
    if not isinstance(languages, Mapping):
        return []
    ordered = sorted(languages.items(), key=lambda item: (-int(item[1] or 0), item[0]))
    return [str(name) for name, _ in ordered[:limit]]


def _link_list(project: Project, *, page_link: bool = False) -> str:
    actions: list[str] = []
    if page_link:
        actions.append(
            f'<a class="pf-action pf-action-quiet" href="projects/{esc_attr(project.slug)}/">Open the project page</a>'
        )
    actions.append(f'<a class="pf-action pf-action-quiet" href="{esc_attr(project.repo_url)}">Source on GitHub</a>')
    for link in project.links:
        actions.append(
            f'<a class="pf-action" href="{esc_attr(link.url)}">{esc(link.label)}'
            f'<span aria-hidden="true"> →</span></a>'
        )
    return '<div class="pf-actions">' + "".join(actions) + "</div>"


def project_card(progress: Progress, project: Project, visuals: Mapping, *, topic_id: str) -> str:
    entry = _repo_entry(visuals, project)
    topics = " ".join(project.topics)
    topic_chips = "".join(topic_chip(progress, topic_id) for topic_id in project.topics)
    languages = _top_languages(entry)
    language_text = ", ".join(languages) if languages else "no language data yet"
    commits = entry.get("commits_4w")
    commits_text = "no data yet" if commits is None else f"{commits} commits in the last 4 weeks"
    card_id = f"project-{project.slug}-{topic_id}"
    return (
        f'<article class="pf-project" id="{esc_attr(card_id)}" '
        f'data-pf-project data-slug="{esc_attr(project.slug)}" data-topics="{esc_attr(topics)}">'
        f'<details class="pf-project-details">'
        f'<summary class="pf-project-summary">'
        f'<span class="pf-project-heading"><span class="pf-project-name">{esc(project.repo_name)}</span>'
        f"{chip(project)}</span>"
        f'<span class="pf-project-topics">{topic_chips}</span>'
        f'<span class="pf-project-desc">{esc(project.description)}</span>'
        f'<span class="pf-project-meta">{_project_meta(entry)}</span>'
        f'<span class="pf-project-toggle" aria-hidden="true"></span>'
        f"</summary>"
        f'<div class="pf-project-body">'
        f"{svg_sparkline(entry.get('commit_activity'))}"
        f'<div class="pf-project-signals">'
        f"<p>{esc(commits_text)}</p>"
        f"<p>Languages: {esc(language_text)}</p>"
        f"</div>"
        f"{language_bars(entry.get('platform_languages'))}"
        f"</div>"
        f"</details>"
        f'<div class="pf-project-actions">{_link_list(project, page_link=True)}</div>'
        f"</article>\n"
    )


def _topic_group(
    progress: Progress,
    topic: Topic,
    projects: list[Project],
    visuals: Mapping,
) -> str:
    if not projects:
        return ""
    hue = topic_hue(progress, topic.id)
    cards = "".join(project_card(progress, project, visuals, topic_id=topic.id) for project in projects)
    count = len(projects)
    return (
        f'<section class="pf-topic-group" data-pf-project-group data-topic-group="{esc_attr(topic.id)}" '
        f'style="--pf-topic-hue: {hue}">'
        f'<header class="pf-group-head">'
        f'<h3><span class="pf-topic-dot" aria-hidden="true"></span>{esc(topic.name)}</h3>'
        f'<p class="pf-group-blurb">{esc(topic.blurb)}</p>'
        f'<span class="pf-group-count" data-pf-count>{count} project{"s" if count != 1 else ""}</span>'
        f"</header>"
        f'<div class="pf-project-grid">{cards}</div>'
        f"</section>"
    )


def _capability_evidence(progress: Progress, capability: Capability, visuals: Mapping) -> tuple[str, str]:
    slugs = set(capability.projects)
    projects = [project for project in progress.projects if project.slug in slugs]
    links = ", ".join(
        f'<a href="projects/{esc_attr(project.slug)}/">{esc(project.repo_name)}</a>' for project in projects
    )
    commits = 0
    have_commits = False
    language_totals: dict[str, int] = {}
    pushes: list[str] = []
    for project in projects:
        entry = _repo_entry(visuals, project)
        value = entry.get("commits_4w")
        if isinstance(value, int):
            commits += value
            have_commits = True
        languages = entry.get("platform_languages") or {}
        if isinstance(languages, Mapping):
            for name, byte_count in languages.items():
                if isinstance(byte_count, int):
                    language_totals[str(name)] = language_totals.get(str(name), 0) + byte_count
        pushed = entry.get("pushed_at")
        if pushed:
            pushes.append(str(pushed)[:10])
    languages = [name for name, _ in sorted(language_totals.items(), key=lambda item: (-item[1], item[0]))[:3]]
    signals: list[str] = []
    if have_commits:
        signals.append(f"{commits} commits in the last 4 weeks")
    if languages:
        signals.append("Languages: " + ", ".join(languages))
    if pushes:
        signals.append("Last push: " + max(pushes))
    signal_text = " · ".join(signals) if signals else "Signal data arrives with the next build."
    return links, signal_text


def capability_card(progress: Progress, capability: Capability, visuals: Mapping) -> str:
    links, signals = _capability_evidence(progress, capability, visuals)
    return (
        f'<article class="pf-capability" data-pf-cap data-topic="{esc_attr(capability.topic)}">'
        f'<h4>{esc(capability.title)}</h4>'
        f'<p class="pf-capability-summary">{esc(capability.summary)}</p>'
        f'<div class="pf-capability-evidence">'
        f'<p><span class="pf-evidence-label">Evidence</span> {links}</p>'
        f'<p class="pf-evidence-signals">{esc(signals)}</p>'
        f"</div>"
        f"</article>\n"
    )


def _capability_group(progress: Progress, topic: Topic, visuals: Mapping) -> str:
    capabilities = progress.capabilities_for_topic(topic.id)
    if not capabilities:
        return ""
    hue = topic_hue(progress, topic.id)
    count = len(capabilities)
    cards = "".join(capability_card(progress, capability, visuals) for capability in capabilities)
    return (
        f'<section class="pf-topic-group pf-cap-group" data-pf-cap-group '
        f'data-topic-group="{esc_attr(topic.id)}" style="--pf-topic-hue: {hue}">'
        f'<header class="pf-group-head">'
        f'<h3><span class="pf-topic-dot" aria-hidden="true"></span>{esc(topic.name)}</h3>'
        f'<p class="pf-group-blurb">{esc(topic.blurb)}</p>'
        f'<span class="pf-group-count" data-pf-count>{count} capabilit{"y" if count == 1 else "ies"}</span>'
        f"</header>"
        f'<div class="pf-cap-grid">{cards}</div>'
        f"</section>"
    )


def _filter_controls(progress: Progress, name: str, *, label: str, expand: bool = False) -> str:
    buttons = [
        f'<button type="button" class="pf-filter" data-pf-filter="{name}" data-value="all" aria-pressed="true">All</button>'
    ]
    for topic in progress.topics:
        buttons.append(
            f'<button type="button" class="pf-filter" data-pf-filter="{name}" '
            f'data-value="{esc_attr(topic.id)}" aria-pressed="false" '
            f'style="--pf-topic-hue: {topic_hue(progress, topic.id)}">{esc(topic.name)}</button>'
        )
    expand_button = (
        '<button type="button" class="pf-filter pf-filter-quiet" data-pf-expand-all '
        'aria-pressed="false">Expand all</button>'
        if expand
        else ""
    )
    return (
        f'<div class="pf-controls" data-pf-controls="{name}" hidden>'
        f'<div class="pf-filters" role="group" aria-label="{esc_attr(label)}">'
        + "".join(buttons)
        + "</div>"
        f'<div class="pf-control-actions">'
        f"{expand_button}"
        f'<span class="pf-filter-status" role="status" aria-live="polite" data-pf-status="{name}"></span>'
        f"</div>"
        f"</div>"
    )


def _render_paragraphs(paragraphs: list[str]) -> str:
    blocks: list[str] = []
    for paragraph in paragraphs:
        lines = [line.strip() for line in paragraph.splitlines() if line.strip()]
        if lines and all(line.startswith("- ") for line in lines):
            items = "".join(f"<li>{esc(line[2:].strip())}</li>" for line in lines)
            blocks.append(f"<ul>{items}</ul>")
        else:
            blocks.append(f"<p>{esc(' '.join(paragraph.split()))}</p>")
    return "".join(blocks)


def _timeline(now_entries: list[NowEntry]) -> str:
    nav = (
        '<div class="pf-timeline-nav" data-pf-timeline-nav hidden>'
        '<button type="button" class="pf-filter pf-filter-quiet" data-pf-timeline-step="-1">Newer</button>'
        '<div class="pf-timeline-dates" role="group" aria-label="Jump to a dated entry" data-pf-timeline-dates></div>'
        '<button type="button" class="pf-filter pf-filter-quiet" data-pf-timeline-step="1">Older</button>'
        "</div>"
        '<p class="pf-filter-status" role="status" aria-live="polite" data-pf-timeline-status></p>'
    )
    entries = "".join(
        f'<li class="pf-timeline-entry" id="now-{entry.date.isoformat()}" '
        f'data-pf-timeline-entry data-date="{entry.date.isoformat()}">'
        f'<span class="pf-timeline-dot" aria-hidden="true"></span>'
        f'<div class="pf-timeline-card">'
        f'<h3><time datetime="{entry.date.isoformat()}">{entry.date.isoformat()}</time></h3>'
        f"{_render_paragraphs(entry.paragraphs)}"
        f"</div>"
        f"</li>"
        for entry in now_entries
    )
    return (
        f'<div class="pf-timeline" data-pf-timeline>{nav}'
        f'<ol class="pf-timeline-list">{entries}</ol>'
        f"</div>"
    )


_FRONT_MATTER = "---\nhide:\n  - navigation\n  - toc\n"


def render_page_backdrop() -> str:
    """Decorative garden backdrop that spans the whole home page.

    The hero scene keeps its own framed art; this layer carries the same sky,
    hills and ground tones behind every section, and closes the page with a
    small pond where two ducks float. Everything here is decorative, static
    markup, so the page reads the same without JavaScript.
    """
    return (
        '<div class="pf-backdrop" aria-hidden="true">'
        '<svg class="pf-backdrop-hills" viewBox="0 0 1200 220" '
        'preserveAspectRatio="none" focusable="false">'
        '<path d="M0 92 C170 66 330 86 500 82 C680 78 820 56 1000 64 '
        'C1090 68 1150 80 1200 74 V220 H0 Z" fill="var(--pf-hill-back-2)"/>'
        '<path d="M0 132 C170 110 330 126 490 130 C660 134 800 106 980 114 '
        'C1090 118 1150 130 1200 126 V220 H0 Z" fill="var(--pf-hill-mid-2)"/>'
        '<path d="M0 166 C190 148 360 164 540 168 C720 172 880 150 1040 156 '
        'C1120 159 1170 166 1200 164 V220 H0 Z" fill="var(--pf-ground-2)"/>'
        "</svg>"
        '<svg class="pf-backdrop-pond" viewBox="0 0 220 100" focusable="false">'
        '<g stroke="var(--pf-pond-2)" stroke-width="1.4" fill="none" opacity=".7">'
        '<path d="M18 78 q8 -16 16 0"/><path d="M196 80 q7 -14 14 0"/></g>'
        '<ellipse cx="110" cy="74" rx="90" ry="17" fill="var(--pf-pond-1)"/>'
        '<ellipse cx="110" cy="74" rx="68" ry="10" fill="var(--pf-pond-2)" opacity=".5"/>'
        '<g stroke="var(--pf-pond-2)" stroke-width="1.2" fill="none" opacity=".8">'
        '<path d="M52 82 q10 -4 20 0"/><path d="M150 84 q9 -4 18 0"/></g>'
        '<g class="pf-duck">'
        '<path d="M78 58 L64 52 L74 64 Z" fill="var(--pf-duck)"/>'
        '<ellipse cx="92" cy="62" rx="18" ry="10" fill="var(--pf-duck)"/>'
        '<path d="M86 60 q8 -5 16 1" stroke="var(--pf-duck-wing)" stroke-width="2.4" '
        'fill="none" stroke-linecap="round"/>'
        '<circle cx="111" cy="49" r="7.5" fill="var(--pf-duck)"/>'
        '<path d="M118 47 L128 50 L118 54 Z" fill="var(--pf-duck-beak)"/>'
        '<circle cx="113" cy="47" r="1.3" fill="var(--pf-duck-ink)"/>'
        "</g>"
        '<g class="pf-duck">'
        '<path d="M150 64 L164 59 L153 69 Z" fill="var(--pf-duck)"/>'
        '<ellipse cx="137" cy="67" rx="14" ry="8" fill="var(--pf-duck)"/>'
        '<path d="M131 65 q-7 -4 -13 0" stroke="var(--pf-duck-wing)" stroke-width="2" '
        'fill="none" stroke-linecap="round"/>'
        '<circle cx="126" cy="57" r="6" fill="var(--pf-duck)"/>'
        '<path d="M120 55 L112 58 L120 61 Z" fill="var(--pf-duck-beak)"/>'
        '<circle cx="124" cy="55" r="1.1" fill="var(--pf-duck-ink)"/>'
        "</g>"
        "</svg>"
        "</div>"
    )


def render_index(progress: Progress, visuals: Mapping, now_entries: list[NowEntry]) -> str:
    project_groups = "".join(
        _topic_group(progress, topic, progress.projects_for_topic(topic.id), visuals)
        for topic in progress.topics
    )
    capability_groups = "".join(_capability_group(progress, topic, visuals) for topic in progress.topics)
    legend = (
        '<aside class="pf-hero-aside" aria-label="Legend"><div class="pf-legend">'
        "<b>How to read the garden</b>"
        '<div class="pf-legend-row"><span class="pf-swatch pf-swatch-grow"></span>'
        " Growing, declared progress</div>"
        '<div class="pf-legend-row"><span class="pf-swatch pf-swatch-fruit"></span>'
        " Hibernating, shipped work (gold fruit)</div>"
        '<div class="pf-legend-row"><span class="pf-swatch pf-swatch-rest"></span>'
        " Resting, not abandoned</div>"
        "</div></aside>"
    )
    rail = (
        '<nav class="pf-rail" aria-label="On this page">'
        '<p class="pf-rail-title">On this page</p>'
        '<ol class="pf-rail-list">'
        '<li><a href="#index">The garden index</a></li>'
        '<li><a href="#now">Now</a></li>'
        '<li><a href="#capabilities">Capabilities by expertise</a></li>'
        '<li><a href="#projects">Projects by expertise</a></li>'
        '<li><a href="#timeline">Timeline</a></li>'
        '<li><a href="#honest-tail">The honest tail</a></li>'
        "</ol></nav>"
    )
    hero = (
        '<section class="pf-hero">'
        '<div class="pf-hero-copy">'
        '<p class="pf-eyebrow">A garden of public work</p>'
        "<h1>Small, deliberate things, <em>growing</em> in the open.</h1>"
        f'<p class="pf-deck">{esc(progress.site.tagline)} Each repository is a tree. '
        "Height is declared progress; gold fruit is something shipped.</p>"
        '<div class="pf-hero-actions">'
        '<a class="pf-pill" href="#index">Wander the garden</a>'
        '<a class="pf-textlink" href="#now">What is growing now</a>'
        f'<a class="pf-textlink" href="https://github.com/{esc_attr(progress.owner)}">GitHub</a>'
        "</div></div>"
        f"{legend}</section>"
    )
    lines: list[str] = [
        _FRONT_MATTER + 'title: "The garden"\n---',
        "",
        '<div class="pf-home">',
        render_page_backdrop(),
        rail,
        '<div class="pf-home-body">',
        hero,
        render_garden_scene(progress),
        render_garden_index(progress, visuals),
        _now_strip(now_entries),
        '<div class="pf-index">',
        '<div class="pf-section-head">'
        '<h2 id="capabilities">Capabilities by expertise</h2>'
        "<p>What I can do, grouped by topic. Each capability names the projects "
        "and the scraped commit and language signals that back it.</p></div>",
        _filter_controls(progress, "cap", label="Filter capabilities by expertise topic"),
        f'<div class="pf-cap-groups" data-pf-cap-groups>{capability_groups}</div>',
        '<div class="pf-section-head">'
        '<h2 id="projects">Projects by expertise</h2>'
        "<p>The same topics, now as the work itself. A project appears under every "
        "topic it belongs to, so filtering always lands on a matching group.</p></div>",
        _filter_controls(progress, "project", label="Filter projects by expertise topic", expand=True),
        f'<div class="pf-project-groups" data-pf-project-groups>{project_groups}</div>',
        '<div class="pf-section-head">'
        '<h2 id="timeline">Timeline</h2>'
        "<p>Dated entries from the public Now log, newest first.</p></div>",
        _timeline(now_entries),
        '<div class="pf-section-head">'
        '<h2 id="honest-tail">The honest tail</h2>'
        "<p>Public repositories that are not curated projects, kept in the open.</p></div>",
        '<ul class="pf-tail">'
        + "".join(
            f'<li><a href="https://github.com/{esc_attr(t.repo)}">{esc(t.repo_name)}</a> · {esc(t.note)}</li>'
            for t in progress.tail
        )
        + "</ul>",
        "</div>",
        f'<p class="pf-contact">{esc(progress.site.contact)}</p>',
        "</div>",
        "</div>",
        "",
    ]
    return "\n".join(lines)


def _story_body(progress: Progress, project: Project, visuals: Mapping) -> str:
    entry = _repo_entry(visuals, project)
    pushed = entry.get("pushed_at")
    commits = entry.get("commits_4w")
    issues = entry.get("open_issues")
    stars = entry.get("stargazers")
    capabilities = progress.capabilities_for_project(project.slug)
    capability_lines = "".join(
        f'<li><strong>{esc(capability.title)}</strong> · {esc(capability.summary)} '
        f'<span class="pf-capability-topic">{esc(progress.topic(capability.topic).name)}</span></li>'
        for capability in capabilities
    ) or "<li>No capability declared for this project yet.</li>"
    proof = (
        f'<div class="pf-proof">'
        f'<div><b>{"—" if commits is None else commits}</b><span>commits / 4 weeks</span></div>'
        f'<div><b>{"—" if issues is None else issues}</b><span>open issues</span></div>'
        f'<div><b>{"—" if stars is None else stars}</b><span>stars</span></div>'
        f"</div>"
    )
    return (
        '<div class="pf-story-body">'
        f"<p>Declared progress for this project is {project.percent}%, hand-maintained in the "
        "public content file. The garden reads that number as tree height; the rest of the "
        "proof signals below are scraped unauthenticated at build time.</p>"
        '<div class="pf-growth">'
        '<div class="pf-growth-head"><span>Declared progress</span>'
        f"<b>{project.percent}%</b></div>"
        f'<div class="pf-bar" role="progressbar" aria-label="Declared progress" '
        f'aria-valuemin="0" aria-valuemax="100" aria-valuenow="{project.percent}">'
        f'<i style="width:{project.percent}%"></i></div>'
        f"{proof}</div>"
        "<h2>Expertise</h2>"
        f'<ul class="pf-capability-list">{capability_lines}</ul>'
        "<h2>Proof signals (scraped at build time)</h2>"
        f"{svg_sparkline(entry.get('commit_activity'))}"
        f'<p class="pf-muted">{esc(project.repo_name)}: commits per week (recent weeks'
        + (", data possibly stale" if entry.get("stale") else "")
        + ")</p>"
        '<ul class="pf-proof-list">'
        f"<li>Last push: <strong>{esc(str(pushed)[:10]) if pushed else '—'}</strong></li>"
        f"<li>Commits in the last four weeks: <strong>{'no data yet' if commits is None else commits}</strong></li>"
        f"<li>Open issues: <strong>{'—' if issues is None else issues}</strong></li>"
        f"<li>Stars: <strong>{'—' if stars is None else stars}</strong></li>"
        "</ul>"
        "<h2>Language mix</h2>"
        f"{language_bars(entry.get('platform_languages'))}"
        f'<p class="pf-source">Source: <a href="{esc_attr(project.repo_url)}">{esc(project.repo)}</a> '
        "on GitHub. Signal data scraped unauthenticated at build time.</p>"
        "</div>"
    )


def render_project_page(progress: Progress, project: Project, visuals: Mapping) -> str:
    entry = _repo_entry(visuals, project)
    pushed = entry.get("pushed_at")
    status = garden_status(project)
    topic_chips = "".join(topic_chip(progress, topic_id) for topic_id in project.topics)
    tags = f'<div class="pf-tags">{topic_chips}</div>' if topic_chips else ""
    last_push = esc(str(pushed)[:10]) if pushed else "built in the open"
    index = progress.projects.index(project)
    hero = _hero_svg(project, index, len(progress.projects))
    lines: list[str] = [
        _FRONT_MATTER + f'title: "{project.repo_name}"\n---',
        "",
        '<article class="pf-story">',
        '<div class="pf-story-top">'
        '<a class="pf-back" href="/">← Back to the garden</a>'
        '<span class="pf-kicker">Garden note</span></div>',
        '<figure class="pf-story-figure">'
        f'<div class="pf-story-art" style="view-transition-name: vt-{esc_attr(project.slug)}">{hero}</div>'
        f'<figcaption class="pf-story-cap">{esc(project.repo_name)} · {esc(status)} · '
        f"{project.percent}% declared progress</figcaption>"
        "</figure>",
        tags,
        f'<h1 id="{esc_attr(project.slug)}">{esc(project.repo_name)}</h1>',
        f'<p class="pf-story-deck">{esc(project.description)}</p>',
        '<div class="pf-byline">'
        '<span class="pf-avatar">PW</span>'
        "<span><b>Patrick Wolf</b></span>"
        '<span class="pf-sep">·</span>'
        f"<span>{esc(status)}</span>"
        '<span class="pf-sep">·</span>'
        f"<span>Last push {last_push}</span>"
        "</div>",
        f"{_link_list(project)}",
        _story_body(progress, project, visuals),
        '<div class="pf-story-end">'
        "<p>That is the whole tree. The garden keeps the rest.</p>"
        '<a class="pf-pill" href="/">Return to the garden</a></div>',
        "</article>",
        "",
    ]
    return "\n".join(lines)


def write_generated_docs(root, progress: Progress, visuals: Mapping, now_entries: list[NowEntry]) -> list[str]:
    """Write index.md + docs/projects/<slug>.md. Returns written relative paths."""
    import pathlib

    docs_dir = pathlib.Path(root) / "docs"
    projects_dir = docs_dir / "projects"
    projects_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    index = docs_dir / "index.md"
    index.write_text(render_index(progress, visuals, now_entries), encoding="utf-8")
    written.append(str(index.relative_to(root)))
    for project in progress.projects:
        page = projects_dir / f"{project.slug}.md"
        page.write_text(render_project_page(progress, project, visuals), encoding="utf-8")
        written.append(str(page.relative_to(root)))
    return written
