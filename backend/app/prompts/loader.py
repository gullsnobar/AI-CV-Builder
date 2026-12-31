"""Load versioned prompt files and fill in their placeholders."""

from dataclasses import dataclass
from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Prompt:
    """One version of the trusted instructions for a task."""

    name: str
    version: int
    template: str

    @property
    def label(self) -> str:
        """Return the name to record with results, such as "jd_analyzer_v2"."""
        return f"{self.name}_v{self.version}"

    def render(self, **values: str) -> str:
        """Return the instructions with every $placeholder filled in.

        Values must come from our own code. CV, job description and interview text
        goes to the model client separately as `untrusted_text`.
        """
        template = Template(self.template)
        expected = set(template.get_identifiers())
        if expected != set(values):
            missing = sorted(expected - set(values))
            unexpected = sorted(set(values) - expected)
            raise ValueError(
                f"{self.label}: missing values {missing}, unexpected values {unexpected}"
            )
        return template.substitute(values)


def load_prompt(name: str, version: int, directory: Path = PROMPTS_DIR) -> Prompt:
    """Read one exact prompt version, or raise FileNotFoundError."""
    path = directory / f"{name}_v{version}.md"
    return Prompt(name=name, version=version, template=path.read_text(encoding="utf-8"))
