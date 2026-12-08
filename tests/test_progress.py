import pytest

from web_portfolio.progress import (
    ProgressError,
    load_progress,
    parse_now_entries,
    parse_progress_text,
)

VALID = """
site:
  title: "Portfolio"
  tagline: "Building in public"
  contact: "Placeholder contact — not set yet."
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
  - id: embedded-hardware
    name: "Embedded and hardware"
    blurb: "Firmware and devices."
projects:
  - slug: data-agent
    repo: wolpatr/data_agent
    status: active
    percent: 65
    description: "Trading research agent: experiments, gates, dry-run arms."
    since: "2026-01-10"
    topics: [applied-ml]
  - slug: lovebird
    repo: wolpatr/lovebird
    status: active
    percent: 40
    description: "ESP32-S3 tamagotchi pets."
    topics: [embedded-hardware]
capabilities:
  - slug: model-pipelines
    topic: applied-ml
    title: "Model pipelines"
    summary: "Training runs with holdouts."
    projects: [data-agent]
tail:
  - repo: wolpatr/minirocket
    note: "Fork"
  - repo: wolpatr/empty-starter
    note: "Placeholder, effectively empty"
"""


def parse(text: str):
    return parse_progress_text(text)


def _drop_top_level_block(text: str, key: str) -> str:
    kept: list[str] = []
    skipping = False
    for line in text.splitlines(keepends=True):
        if line.strip() and not line[:1].isspace():
            skipping = line.startswith(f"{key}:")
        if not skipping:
            kept.append(line)
    return "".join(kept)


class TestValidProgress:
    def test_valid_document_round_trips(self):
        p = parse(VALID)
        assert p.site.title == "Portfolio"
        assert p.arms.live_count == 2
        assert p.evidence.trials_recorded == 15
        assert [proj.slug for proj in p.projects] == ["data-agent", "lovebird"]
        assert p.projects[0].repo == "wolpatr/data_agent"
        assert p.projects[0].status == "active"
        assert p.projects[0].percent == 65
        # since parses to a real date, not a string
        assert p.projects[0].since.isoformat() == "2026-01-10"
        assert [topic.id for topic in p.topics] == ["applied-ml", "embedded-hardware"]
        assert p.projects[0].topics == ("applied-ml",)
        assert p.projects[1].topics == ("embedded-hardware",)
        assert p.capabilities[0].slug == "model-pipelines"
        assert p.capabilities[0].projects == ("data-agent",)
        assert p.capabilities_for_topic("applied-ml")[0].slug == "model-pipelines"
        assert p.capabilities_for_project("data-agent")[0].slug == "model-pipelines"
        assert len(p.tail) == 2
        assert p.tail[0].note == "Fork"


class TestStrictness:
    def test_unknown_top_level_key_refused(self):
        with pytest.raises(ProgressError) as err:
            parse(VALID + "\nanalytics: true\n")
        assert "analytics" in str(err.value)

    def test_unknown_project_key_refused(self):
        text = VALID.replace("description: \"Trading research agent: experiments, gates, dry-run arms.\"\n", 
                             "description: \"Trading research agent: experiments, gates, dry-run arms.\"\n    private_notes: secret\n")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "private_notes" in str(err.value)

    def test_tail_entries_take_no_progress_storytelling(self):
        text = VALID.replace("    note: \"Fork\"", "    note: \"Fork\"\n    percent: 20")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "percent" in str(err.value)


class TestPercentBounds:
    @pytest.mark.parametrize(
        "bad_yaml",
        ["101", "-5", '"65"', "65.5", "true"],
        ids=["too-high", "negative", "string", "float", "bool"],
    )
    def test_percent_must_be_int_within_0_100(self, bad_yaml):
        text = VALID.replace("percent: 65", f"percent: {bad_yaml}")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "percent" in str(err.value).lower()


class TestSlugs:
    def test_slug_must_be_kebab_case(self):
        text = VALID.replace("slug: data-agent", "slug: Data Agent")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "slug" in str(err.value).lower()

    def test_slugs_must_be_unique(self):
        text = VALID.replace("slug: lovebird", "slug: data-agent")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "duplicate" in str(err.value).lower()


class TestDeclaredValues:
    def test_status_must_be_declared_kind(self):
        text = VALID.replace("status: active\n    percent: 65", "status: cancelled\n    percent: 65")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "status" in str(err.value).lower()

    def test_shipped_resting_is_a_status(self):
        text = VALID.replace("status: active\n    percent: 65", "status: shipped-resting\n    percent: 65")
        p = parse(text)
        assert p.projects[0].status == "shipped-resting"

    def test_repo_must_be_owner_and_name(self):
        text = VALID.replace("repo: wolpatr/data_agent", "repo: data_agent")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "repo" in str(err.value).lower()

    def test_since_must_be_a_date(self):
        text = VALID.replace("since: \"2026-01-10\"", "since: \"last January\"")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "since" in str(err.value).lower()


class TestLoadFromFile:
    def test_load_progress_reads_yaml_from_disk(self, tmp_path):
        path = tmp_path / "progress.yaml"
        path.write_text(VALID, encoding="utf-8")
        p = load_progress(path)
        assert p.arms.live_count == 2

    def test_missing_file_is_a_progress_error(self, tmp_path):
        with pytest.raises(ProgressError):
            load_progress(tmp_path / "nope.yaml")


VALID_NOW = """
## 2026-11-11

Two dry-run arms went live yesterday on paper trading. The RSS news
adapter shipped into the comparison arm.

Paragraph two of the same entry.

## 2026-10-28

Started the portfolio build.
"""


class TestNowEntries:
    def test_entries_listed_latest_first(self):
        entries = parse_now_entries(VALID_NOW)
        assert [e.date.isoformat() for e in entries] == ["2026-11-11", "2026-10-28"]

    def test_first_paragraph_is_the_hero_summary(self):
        entries = parse_now_entries(VALID_NOW)
        assert entries[0].paragraphs[0].startswith("Two dry-run arms went live")

    def test_non_dated_heading_refused(self):
        with pytest.raises(ProgressError):
            parse_now_entries("## Latest update\n\nText\n")

    def test_h1_title_refused_the_file_starts_with_dated_entries(self):
        with pytest.raises(ProgressError):
            parse_now_entries("# Now\n\n## 2026-11-11\n\nBody\n")

    def test_order_must_be_latest_first(self):
        asc = "## 2026-10-28\n\nA\n\n## 2026-11-11\n\nB\n"
        with pytest.raises(ProgressError):
            parse_now_entries(asc)


class TestExpertiseModel:
    def test_project_topic_must_be_declared(self):
        text = VALID.replace("topics: [applied-ml]\n", "topics: [unknown-topic]\n", 1)
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "unknown topic" in str(err.value).lower()

    def test_project_needs_at_least_one_topic(self):
        text = VALID.replace("    topics: [applied-ml]\n", "    topics: []\n", 1)
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "topics" in str(err.value).lower()

    def test_duplicate_topic_ids_refused(self):
        text = VALID.replace(
            '  - id: embedded-hardware\n    name: "Embedded and hardware"\n    blurb: "Firmware and devices."\n',
            '  - id: applied-ml\n    name: "Duplicate"\n    blurb: "Same id."\n',
        )
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "duplicate" in str(err.value).lower()

    def test_capability_topic_must_be_declared(self):
        text = VALID.replace("    topic: applied-ml\n", "    topic: backend-apis\n", 1)
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "unknown topic" in str(err.value).lower()

    def test_capability_projects_must_exist(self):
        text = VALID.replace("    projects: [data-agent]\n", "    projects: [ghost-project]\n")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "unknown project" in str(err.value).lower()

    def test_capability_slugs_must_be_unique(self):
        capability = (
            "  - slug: model-pipelines\n"
            "    topic: applied-ml\n"
            '    title: "Second"\n'
            '    summary: "Duplicate slug."\n'
            "    projects: [lovebird]\n"
        )
        text = VALID.replace("tail:\n", capability + "tail:\n")
        with pytest.raises(ProgressError) as err:
            parse(text)
        assert "duplicate" in str(err.value).lower()

    def test_project_links_parse_and_must_be_https(self):
        text = VALID.replace(
            "    topics: [applied-ml]\n",
            "    topics: [applied-ml]\n    links:\n      - label: \"Try the quiz\"\n        url: \"https://example.test/quiz/\"\n",
            1,
        )
        p = parse(text)
        assert p.projects[0].links[0].label == "Try the quiz"
        assert p.projects[0].links[0].url == "https://example.test/quiz/"

        bad = text.replace("https://example.test/quiz/", "http://example.test/quiz/")
        with pytest.raises(ProgressError) as err:
            parse(bad)
        assert "https" in str(err.value).lower()

    def test_topics_and_capabilities_are_required(self):
        for key in ("topics", "capabilities"):
            with pytest.raises(ProgressError) as err:
                parse(_drop_top_level_block(VALID, key))
            assert f"missing key(s) {key}" in str(err.value).lower()
