"""Edge cases for skills.py: frontmatter parsing, activation, save/delete."""
import pytest

import skills


def _write_skill(base, filename, text):
    sd = skills.skills_dir()
    sd.mkdir(parents=True, exist_ok=True)
    (sd / filename).write_text(text, encoding="utf-8")


def test_skills_dir_is_project_scoped(project):
    assert str(project) in str(skills.skills_dir())


def test_list_skills_missing_dir(project):
    assert skills.list_skills() == []


def test_list_skills_empty_dir(project):
    skills.skills_dir().mkdir(parents=True)
    assert skills.list_skills() == []


def test_list_skills_plain_markdown(project):
    _write_skill(project, "plain.md", "Body text")
    assert skills.list_skills() == [{"file": "plain.md", "name": "plain", "trigger": "",
                                     "active": True, "body": "Body text"}]


def test_list_skills_frontmatter_fields(project):
    _write_skill(project, "voice.md",
                 "---\nname: Voice\ntrigger: always\nactive: false\nignored line\n---\n\nBody\n")
    [entry] = skills.list_skills()
    assert entry == {"file": "voice.md", "name": "Voice", "trigger": "always",
                     "active": False, "body": "Body"}


@pytest.mark.parametrize("value,expected", [
    ("true", True), ("1", True), ("yes", True), ("TRUE", True),
    ("false", False), ("0", False), ("no", False), ("", False),
])
def test_list_skills_active_flag_parsing(project, value, expected):
    _write_skill(project, "s.md", f"---\nactive: {value}\n---\nbody")
    assert skills.list_skills()[0]["active"] is expected


def test_list_skills_unclosed_frontmatter_treated_as_body(project):
    text = "---\nname: X\n"
    _write_skill(project, "broken.md", text)
    [entry] = skills.list_skills()
    assert entry["name"] == "broken"
    assert entry["trigger"] == ""
    assert entry["body"] == text


def test_list_skills_sorted_by_filename(project):
    _write_skill(project, "b.md", "B")
    _write_skill(project, "a.md", "A")
    assert [s["file"] for s in skills.list_skills()] == ["a.md", "b.md"]


def test_load_active_skills_filters_inactive_and_triggered(project):
    _write_skill(project, "always.md", "---\nname: Always\ntrigger: always\n---\nA")
    _write_skill(project, "empty.md", "---\nname: Empty\ntrigger:\n---\nE")
    _write_skill(project, "fight.md", "---\nname: Fight\ntrigger: fight\n---\nF")
    _write_skill(project, "off.md", "---\nname: Off\ntrigger: always\nactive: false\n---\nO")
    assert [s["name"] for s in skills.load_active_skills("")] == ["Always", "Empty"]
    assert [s["name"] for s in skills.load_active_skills("A FIGHT scene")] == ["Always", "Empty", "Fight"]
    assert [s["name"] for s in skills.load_active_skills("calm")] == ["Always", "Empty"]


def test_skills_prompt_block_empty(project):
    assert skills.skills_prompt_block() == ""


def test_skills_prompt_block_contains_header_and_body(project):
    _write_skill(project, "s.md", "---\nname: Voice\ntrigger: always\n---\nUse short sentences.")
    block = skills.skills_prompt_block()
    assert block.startswith("APPLICABLE WRITING/BRIEFING SKILLS (follow these):")
    assert "--- Skill: Voice ---" in block
    assert "Use short sentences." in block


def test_save_skill_round_trip(project):
    skills.save_skill("style.md", "Style", "always", True, "Body")
    [entry] = skills.list_skills()
    assert entry["name"] == "Style"
    assert entry["trigger"] == "always"
    assert entry["active"] is True
    assert entry["body"] == "Body"
    assert "active: true" in (skills.skills_dir() / "style.md").read_text(encoding="utf-8")


def test_save_skill_overwrites(project):
    skills.save_skill("style.md", "One", "always", True, "First")
    skills.save_skill("style.md", "Two", "never", False, "Second")
    [entry] = skills.list_skills()
    assert entry["name"] == "Two" and entry["active"] is False and entry["body"] == "Second"


def test_delete_skill_existing_and_missing(project):
    skills.save_skill("style.md", "Style", "always", True, "Body")
    assert skills.delete_skill("style.md") is True
    assert skills.delete_skill("style.md") is False
