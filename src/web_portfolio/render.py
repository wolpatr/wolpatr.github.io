"""Render glue (not a TDD seam, spec §7): generated docs from the declared
content (progress.yaml), the scraped signals (visuals.json) and the hand-written
now.md. Everything HTML-side is escaped; visuals are inline SVG + CSS bars, and
the local portfolio.js only enhances markup that already reads without it.
"""

from __future__ import annotations

import html
from collections.abc import Mapping

from web_portfolio.progress import Capability, NowEntry, Progress, Project, Topic

_SPARK_WIDTH, _SPARK_HEIGHT = 140, 32
_TOPIC_HUES = (214, 152, 282, 26, 190, 330)


def esc(text: object) -> str:
    return html.escape(str(text if text is not None else ""), quote=False)


def esc_attr(text: object) -> str:
    return html.escape(str(text if text is not None else ""), quote=True)


def topic_hue(progress: Progress, topic_id: str) -> int:
    for index, topic in enumerate(progress.topics):
        if topic.id == topic_id:
            return _TOPIC_HUES[index % len(_TOPIC_HUES)]
    return _TOPIC_HUES[0]


def topic_chip(progress: Progress, topic_id: str) -> str:
    topic = progress.topic(topic_id)
    hue = topic_hue(progress, topic_id)
    return (
        f'<span class="pf-topic-chip" style="--pf-topic-hue: {hue}">{esc(topic.name)}</span>'
    )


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


def percent_bar(project: Project) -> str:
    return (
        f'<div class="pf-bar" role="progressbar" aria-label="Declared progress" '
        f'aria-valuemin="0" aria-valuemax="100" aria-valuenow="{project.percent}">'
        f'<div class="pf-bar-fill" style="width: {project.percent}%;"></div></div>\n'
        f'<p class="pf-bar-caption"><strong>{project.percent}%</strong> declared progress, hand-maintained</p>\n'
    )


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


def project_card(progress: Progress, project: Project, visuals: Mapping, *, topic_id: str | None = None) -> str:
    entry = _repo_entry(visuals, project)
    topics = " ".join(project.topics)
    topic_chips = "".join(topic_chip(progress, topic_id) for topic_id in project.topics)
    languages = _top_languages(entry)
    language_text = ", ".join(languages) if languages else "no language data yet"
    commits = entry.get("commits_4w")
    commits_text = "no data yet" if commits is None else f"{commits} commits in the last 4 weeks"
    card_id = f"project-{project.slug}" + (f"-{topic_id}" if topic_id else "")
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
    *,
    kind: str,
) -> str:
    if not projects:
        return ""
    hue = topic_hue(progress, topic.id)
    cards = "".join(
        project_card(progress, project, visuals, topic_id=topic.id) if kind == "projects" else ""
        for project in projects
    )
    count = len(projects)
    group_attr = "data-pf-project-group" if kind == "projects" else "data-pf-cap-group"
    return (
        f'<section class="pf-topic-group" {group_attr} data-topic-group="{esc_attr(topic.id)}" '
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


def render_index(progress: Progress, visuals: Mapping, now_entries: list[NowEntry]) -> str:
    project_groups = "".join(
        _topic_group(progress, topic, progress.projects_for_topic(topic.id), visuals, kind="projects")
        for topic in progress.topics
    )
    capability_groups = "".join(_capability_group(progress, topic, visuals) for topic in progress.topics)
    lines: list[str] = [
        f"# {esc(progress.site.title)}",
        "",
        f"*{esc(progress.site.tagline)}*",
        "",
        '<p class="pf-lede">Every project and capability below is grouped by expertise. '
        "Filter by topic, open a project for its proof signals, or walk the dated log.</p>",
        "",
        "## Now",
        "",
        esc(now_entries[0].summary),
        "",
        "[Read the full Now log →](now.md)",
        "",
        "## Live evidence",
        "",
        '<div class="pf-tiles">'
        + f'<div class="pf-tile"><div class="pf-tile-value">{progress.arms.live_count}</div>'
        + '<div class="pf-tile-label">dry-run arms live</div></div>'
        + f'<div class="pf-tile"><div class="pf-tile-value">{progress.evidence.trials_recorded}</div>'
        + '<div class="pf-tile-label">trials recorded</div></div>'
        + f'<div class="pf-tile"><div class="pf-tile-value">{progress.evidence.gate_week}</div>'
        + '<div class="pf-tile-label">gate week (v0.1)</div></div>'
        + f'<div class="pf-tile"><div class="pf-tile-value">{esc(visuals.get("user", {}).get("public_repos", ""))}</div>'
        + '<div class="pf-tile-label">public repos</div></div>'
        + "</div>",
        "",
        f"*{esc(progress.arms.statement)}*",
        "",
        "## Capabilities by expertise",
        "",
        '<p class="pf-section-lede">What I can do, grouped by topic. Each capability names the projects '
        "and the scraped commit and language signals that back it.</p>",
        "",
        _filter_controls(progress, "cap", label="Filter capabilities by expertise topic"),
        "",
        f'<div class="pf-cap-groups" data-pf-cap-groups>{capability_groups}</div>',
        "",
        "## Projects by expertise",
        "",
        '<p class="pf-section-lede">The same topics, now as the work itself. A project appears under every '
        "topic it belongs to, so filtering always lands on a matching group. Open a card for commit "
        "activity, languages, and links.</p>",
        "",
        _filter_controls(progress, "project", label="Filter projects by expertise topic", expand=True),
        "",
        f'<div class="pf-project-groups" data-pf-project-groups>{project_groups}</div>',
        "",
        "## Timeline",
        "",
        '<p class="pf-section-lede">Dated entries from the public Now log, newest first.</p>',
        "",
        _timeline(now_entries),
        "",
        "## The honest tail",
        "",
        '<ul class="pf-tail">'
        + "".join(
            f'<li><a href="https://github.com/{esc_attr(t.repo)}">{esc(t.repo_name)}</a> · {esc(t.note)}</li>'
            for t in progress.tail
        )
        + "</ul>",
        "",
        "---",
        "",
        esc(progress.site.contact),
        "",
    ]
    return "\n".join(lines)


def render_project_page(progress: Progress, project: Project, visuals: Mapping) -> str:
    entry = _repo_entry(visuals, project)
    pushed = entry.get("pushed_at")
    created = entry.get("created_at")
    commits = entry.get("commits_4w")
    stale = bool(entry.get("stale"))
    issues = entry.get("open_issues")
    stars = entry.get("stargazers")
    topic_chips = "".join(topic_chip(progress, topic_id) for topic_id in project.topics)
    capabilities = progress.capabilities_for_project(project.slug)
    capability_lines = "".join(
        f'<li><strong>{esc(capability.title)}</strong> · {esc(capability.summary)} '
        f'<span class="pf-capability-topic">{esc(progress.topic(capability.topic).name)}</span></li>'
        for capability in capabilities
    ) or "<li>No capability declared for this project yet.</li>"
    lines: list[str] = [
        f"# {esc(project.repo_name)}",
        "",
        f'<p class="pf-project-topics">{topic_chips}</p>',
        "",
        f"{chip(project)} · repo since {esc(str(created)[:10]) if created else '—'}",
        "",
        percent_bar(project),
        "",
        esc(project.description),
        "",
        _link_list(project),
        "",
        "## Expertise",
        "",
        "<ul class=\"pf-capability-list\">" + capability_lines + "</ul>",
        "",
        "## Proof signals (scraped at build time)",
        "",
        '<div class="pf-proof">'
        + svg_sparkline(entry.get("commit_activity"))
        + f'<p class="pf-proof-caption">{esc(project.repo_name)}: commits per week (recent weeks'
        + (", data possibly stale" if stale else "")
        + ")</p>"
        + "<ul class=\"pf-proof-list\">"
        + (
            f"<li>Last push: <strong>{esc(str(pushed)[:10])}</strong></li>"
            f"<li>Commits in the last four weeks: <strong>{'no data yet' if commits is None else commits}</strong></li>"
            f"<li>Open issues: <strong>{'—' if issues is None else issues}</strong></li>"
            f"<li>Stars: <strong>{'—' if stars is None else stars}</strong></li>"
        )
        + "</ul>"
        + "</div>",
        "",
        "## Language mix",
        "",
        language_bars(entry.get("platform_languages")),
        "",
        "---",
        "",
        f"Source: [{esc(project.repo)}]({esc(project.repo_url)}) on GitHub · signal data scraped unauthenticated at build time.",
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
