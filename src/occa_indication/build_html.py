"""Render the interactive HTML deliverable to output/indication.html.

Pipeline:
  load curated inputs -> precompute scenario grid -> render Jinja template
  with embedded JSON. Final indication math runs client-side in JS.
"""

from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from .loaders import load_inputs
from .pipeline import precompute


def render_html(project_root: Path) -> Path:
    project_root = Path(project_root)
    inputs_dir = project_root / "data" / "inputs"
    template_dir = project_root / "web"
    output_path = project_root / "output" / "indication.html"

    inp = load_inputs(inputs_dir)
    data = precompute(inp)

    # Separate the LDF curve dict for the development-pattern chart.
    ldf_curves = {cov: cfg.development_pct for cov, cfg in inp.ldfs.items()}

    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=False)
    template = env.get_template("template.html")
    html = template.render(
        data=data,
        data_json=json.dumps(data, default=_json_safe),
        ldf_curves_json=json.dumps(ldf_curves),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path


def _json_safe(o):
    if hasattr(o, "__dict__"):
        return o.__dict__
    raise TypeError(f"Not JSON serializable: {type(o).__name__}")


def main():
    here = Path(__file__).resolve().parents[2]
    out = render_html(here)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
