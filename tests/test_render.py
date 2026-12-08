from web_portfolio.progress import parse_now_entries, parse_progress_text
from web_portfolio.render import render_index, render_project_page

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
