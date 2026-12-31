"""Tests for loading and filling in versioned prompt files."""

from string import Template

import pytest

from app.prompts.loader import PROMPTS_DIR, Prompt, load_prompt


def test_versions_load_as_separate_prompts():
    """Asking for a version returns that version's text and label."""
    basic = load_prompt("jd_analyzer", 1)
    engineered = load_prompt("jd_analyzer", 2)

    assert (basic.label, engineered.label) == ("jd_analyzer_v1", "jd_analyzer_v2")
    assert basic.template != engineered.template


def test_unknown_version_is_an_error():
    """A missing version must not silently fall back to another one."""
    with pytest.raises(FileNotFoundError):
        load_prompt("jd_analyzer", 999)


def test_render_fills_placeholders_and_keeps_json_braces():
    """Placeholders are replaced; JSON examples and escaped dollars survive."""
    prompt = Prompt("example", 1, 'Pick from $options. Cost: $$5. {"role": "Chef"}')

    assert prompt.render(options="a, b") == 'Pick from a, b. Cost: $5. {"role": "Chef"}'


@pytest.mark.parametrize("values", [{}, {"options": "a", "typo": "b"}])
def test_render_rejects_missing_or_unexpected_values(values):
    """A forgotten or misspelled value fails before any model is called."""
    with pytest.raises(ValueError, match="example_v1"):
        Prompt("example", 1, "Pick from $options.").render(**values)


def test_placeholder_like_text_inside_a_value_is_not_expanded():
    """Values are inserted as plain text, not treated as another template."""
    prompt = Prompt("example", 1, "Pick from $options.")

    assert prompt.render(options="$secret") == "Pick from $secret."


@pytest.mark.parametrize("path", sorted(PROMPTS_DIR.glob("*_v*.md")), ids=lambda p: p.stem)
def test_every_prompt_file_is_a_valid_template(path):
    """Catch empty files and stray dollar signs in every saved prompt."""
    name, version = path.stem.rsplit("_v", 1)
    prompt = load_prompt(name, int(version))
    placeholders = Template(prompt.template).get_identifiers()

    assert prompt.render(**{key: "value" for key in placeholders}).strip()
