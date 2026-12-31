import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "filename, content, error",
    [
        ("content/index.html", "{% if %}", "TemplateSyntaxError"),
        ("data/settings.json", "{", "JSONDecodeError"),
    ],
)
def test_generation_error_fails_cli(tmp_path, filename, content, error):
    source = tmp_path / "input" / filename
    source.parent.mkdir(parents=True)
    source.write_text(content)

    result = subprocess.run(
        [sys.executable, "-m", "sssimp"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert error in result.stderr
    assert result.returncode != 0
    assert "Generation finished" not in result.stdout
