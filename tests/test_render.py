import math
import re

from web_portfolio.progress import parse_now_entries, parse_progress_text
from web_portfolio.render import (
    garden_status,
    render_garden_scene,
    render_index,
    render_project_page,
    tree_geometry,
)

CONTENT = """
site:
  title: "Portfolio"
  tagline: "Building in public"
  contact: "Placeholder contact."
arms:
  live_count: 2
  statement: "Two dry-run arms live."
evidence:
  trials_recorded: 15
  gate_week: 1
topics:
  - id: applied-ml
    name: "Applied ML"
    blurb: "Models on real signals."
  - id: backend-apis
    name: "Backend and APIs"
    blurb: "Services built to be tested."
  - id: data-experimentation
    name: "Data and experimentation"
    blurb: "Ledgers and honest evaluation."
projects:
  - slug: data-agent
    repo: wolpatr/data_agent
    status: active
    percent: 65
    description: "Trading research agent."
    topics: [applied-ml, data-experimentation]
  - slug: pc-claim-intake-api
    repo: wolpatr/pc-claim-intake-api
    status: active
    percent: 60
    description: "Claim intake API with a study quiz."
    topics: [backend-apis]
    links:
      - label: "Try the quiz"
        url: "https://wolpatr.github.io/pc-claim-intake-api/"
capabilities:
  - slug: model-pipelines
    topic: applied-ml
    title: "Model pipelines"
    summary: "Training runs with holdouts."
    projects: [data-agent]
  - slug: rest-intake
    topic: backend-apis
    title: "REST intake APIs"
    summary: "Validated endpoints with one error shape."
    projects: [pc-claim-intake-api]
tail: []
"""

VISUALS = {
    "user": {"public_repos": 10},
    "repos": {
        "wolpatr/data_agent": {
            "pushed_at": "2026-11-10T20:59:15Z",
            "created_at": "2026-11-10T20:59:06Z",
            "commits_4w": 21,
            "platform_languages": {"Python": 100, "JavaScript": 20},
            "commit_activity": [{"total": 1}, {"total": 3}],
        },
        "wolpatr/pc-claim-intake-api": {
            "pushed_at": "2026-11-24T00:38:49Z",
            "created_at": "2026-11-18T15:20:19Z",
            "commits_4w": 4,
            "platform_languages": {"Java": 90, "CSS": 10},
            "commit_activity": [{"total": 2}, {"total": 2}],
        },
    },
}

NOW = """
## 2026-11-11

Two dry-run arms went live.

- Arms live since 2026-11-10.

## 2026-10-28

Started the portfolio build.
"""


def build():
    return parse_progress_text(CONTENT)


def test_index_groups_projects_and_capabilities_by_topic():
    progress = build()
    html = render_index(progress, VISUALS, parse_now_entries(NOW))
    assert "Capabilities by expertise" in html
    assert "Projects by expertise" in html
    assert 'data-pf-filter="project"' in html
    assert 'data-pf-filter="cap"' in html
    assert 'data-pf-project' in html
    assert 'data-pf-cap' in html
    assert "Applied ML" in html
    assert "Backend and APIs" in html
    assert "Model pipelines" in html
    assert "REST intake APIs" in html
    assert "21 commits in the last 4 weeks" in html
    assert "4 commits in the last 4 weeks" in html
    assert 'data-topic-group="data-experimentation"' in html
    assert html.count('data-slug="data-agent"') == 2


def test_index_rail_links_every_home_section():
    progress = build()
    html = render_index(progress, VISUALS, parse_now_entries(NOW))
    rail = re.search(r'<nav class="pf-rail".*?</nav>', html, re.S)
    assert rail, "home page must render a section rail nav"
    assert 'aria-label="On this page"' in rail.group(0)
    targets = re.findall(r'href="#([\w-]+)"', rail.group(0))
    assert targets == [
        "index",
        "now",
        "capabilities",
        "projects",
        "timeline",
        "honest-tail",
    ]
    for target in targets:
        assert f'id="{target}"' in html, f"rail target #{target} has no anchor id"


def test_index_renders_a_readable_timeline_without_javascript():
    progress = build()
    html = render_index(progress, VISUALS, parse_now_entries(NOW))
    assert 'data-pf-timeline' in html
    assert 'data-date="2026-11-11"' in html
    assert 'data-date="2026-10-28"' in html
    assert "Started the portfolio build." in html
    assert "<script" not in html


def test_index_exposes_the_public_quiz_action():
    progress = build()
    html = render_index(progress, VISUALS, parse_now_entries(NOW))
    assert "Try the quiz" in html
    assert 'href="https://wolpatr.github.io/pc-claim-intake-api/"' in html


def test_project_page_lists_topics_capabilities_and_quiz():
    progress = build()
    project = progress.projects[1]
    html = render_project_page(progress, project, VISUALS)
    assert "Claim intake API with a study quiz." in html
    assert "Backend and APIs" in html
    assert "REST intake APIs" in html
    assert "Try the quiz" in html
    assert "https://wolpatr.github.io/pc-claim-intake-api/" in html


def test_declared_text_is_escaped():
    progress = parse_progress_text(
        CONTENT.replace("Trading research agent.", "A <script>alert(1)</script> agent.")
    )
    html = render_index(progress, VISUALS, parse_now_entries(NOW))
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


SHIPPED_CONTENT = CONTENT.replace(
    "    status: active\n    percent: 60", "    status: shipped\n    percent: 100"
)


def test_garden_scene_is_accessible_and_links_every_tree():
    progress = build()
    html = render_index(progress, VISUALS, parse_now_entries(NOW))
    assert 'class="pf-scene"' in html
    assert '<title id="pf-garden-title"' in html
    assert '<desc id="pf-garden-desc"' in html
    assert html.count('class="pf-tree"') == len(progress.projects)
    names = re.findall(r"view-transition-name: (vt-[a-z0-9-]+)", html)
    assert names and len(names) == len(progress.projects)
    assert len(names) == len(set(names)), "view-transition-name must be unique per document"
    for project in progress.projects:
        assert f'data-project="{project.slug}"' in html
        assert f'href="/projects/{project.slug}/"' in html
        assert f"vt-{project.slug}" in names
        assert f"{project.repo_name}" in html
    # The one-link-per-tree names carry status and declared progress in words.
    assert "percent declared progress" in html


def test_home_page_carries_a_garden_backdrop_with_two_ducks():
    progress = build()
    html = render_index(progress, VISUALS, parse_now_entries(NOW))
    backdrop = re.search(
        r'<div class="pf-backdrop" aria-hidden="true">.*?</div>', html, re.S
    )
    assert backdrop, "home page must render a decorative page-wide backdrop"
    assert 'class="pf-backdrop-hills"' in backdrop.group(0)
    assert 'class="pf-backdrop-pond"' in backdrop.group(0)
    assert html.count('class="pf-duck"') == 2, "the backdrop must hold exactly two ducks"


def test_shipped_work_reads_hibernating_not_fruiting():
    progress = parse_progress_text(SHIPPED_CONTENT)
    index_html = render_index(progress, VISUALS, parse_now_entries(NOW))
    story_html = render_project_page(progress, progress.projects[1], VISUALS)
    for html in (index_html, story_html):
        assert "Hibernating" in html
        assert "Fruiting" not in html
    assert garden_status(progress.projects[1]) == "Hibernating"
    assert "Hibernating, 100 percent declared progress" in index_html


def test_fruit_spacing_keeps_fruit_apart_in_the_canopy():
    progress = parse_progress_text(SHIPPED_CONTENT)
    count = len(progress.projects)
    saw_multi = False
    for index, project in enumerate(progress.projects):
        geo = tree_geometry(project, index, count)
        fruits = geo["fruits"]
        if len(fruits) < 2:
            continue
        saw_multi = True
        for a in range(len(fruits)):
            for b in range(a + 1, len(fruits)):
                gap = math.dist(
                    (fruits[a]["x"], fruits[a]["y"]),
                    (fruits[b]["x"], fruits[b]["y"]),
                ) - (fruits[a]["s"] + fruits[b]["s"])
                assert gap >= 6, f"{project.slug}: fruit {a}/{b} only {gap:.1f}px apart"
    assert saw_multi


def test_gold_fruit_is_reserved_for_shipped_work():
    growing = build()
    count = len(growing.projects)
    for index, project in enumerate(growing.projects):
        geo = tree_geometry(project, index, count)
        assert not project.status.startswith("shipped")
        assert geo["fruits"] == [], f"{project.slug} is growing yet carries gold fruit"
    shipped = parse_progress_text(SHIPPED_CONTENT)
    shipped_project = shipped.projects[1]
    geo = tree_geometry(shipped_project, 1, len(shipped.projects))
    assert len(geo["fruits"]) == 6


def test_index_thumbnail_gold_fruit_follows_shipped_status():
    for content, visuals in ((CONTENT, VISUALS), (SHIPPED_CONTENT, VISUALS)):
        progress = parse_progress_text(content)
        html = render_index(progress, visuals, parse_now_entries(NOW))
        thumbs = re.findall(r'<div class="pf-thumb">(.*?)</div>', html, re.S)
        assert len(thumbs) == len(progress.projects)
        for project, thumb in zip(progress.projects, thumbs):
            assert ("#e8a33d" in thumb) == project.status.startswith("shipped")


def test_garden_geometry_is_deterministic_and_progress_driven():
    progress = parse_progress_text(SHIPPED_CONTENT)
    project = progress.projects[1]
    first = tree_geometry(project, 1, len(progress.projects))
    second = tree_geometry(project, 1, len(progress.projects))
    assert first == second
    assert first["h"] > tree_geometry(progress.projects[0], 0, len(progress.projects))["h"]
    assert first["canopy"] != tree_geometry(progress.projects[0], 0, len(progress.projects))["canopy"]


def test_project_story_hero_shares_one_transition_name():
    progress = build()
    project = progress.projects[1]
    story = render_project_page(progress, project, VISUALS)
    assert f'view-transition-name: vt-{project.slug}' in story
    assert story.count("view-transition-name: vt-") == 1

