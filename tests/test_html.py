import sssimp
from sssimp.generators import html


def test_pages_are_rendered_in_href_order(tmp_path, monkeypatch):
    monkeypatch.setattr(sssimp, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(html.jinja, "globals", html.jinja.globals.copy())
    template = tmp_path / "links.html"
    template.write_text("{{ pages | map(attribute='href') | join(',') }}")

    # Force a particular discovery order instead of relying on set iteration.
    paths = ["z/index.html", "about.html", "a/index.html"]
    pages = [html.Page(template, tmp_path / path) for path in paths]
    monkeypatch.setattr(html, "PAGES", pages)

    html.main()

    for page in pages:
        assert page.target.read_text() == "a/index.html,about.html,z/index.html\n"
