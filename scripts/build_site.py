"""Builds the public web page, where the generator runs in the browser of the visitor.

python scripts/build_site.py <folder>
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

from marsterrain import app

package = Path(app.__file__).parent
out = Path(sys.argv[1])
shutil.copytree(package / "web", out, dirs_exist_ok=True)
page = out / "index.html"
page.write_text(page.read_text().replace('<html lang="de">', '<html lang="de" data-engine="browser">'))
(out / "settings.json").write_text(json.dumps(app.settings_info()))
shutil.copy(package / "data/hirise_models.json", out / "models.json")
with zipfile.ZipFile(out / "marsterrain.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted([*package.glob("*.py"), *package.glob("data/*.json")]):
        z.write(p, p.relative_to(package.parent))

# the first terrain is ready before Python has loaded
start = out / "start"
start.mkdir(exist_ok=True)
engine = app.App(out, "mars")
made = engine.make({}, False)
(start / "made.json").write_text(json.dumps(made | dict(id="start")))
(start / "mesh").write_bytes(engine.mesh(made["id"]))
(start / "ground").write_bytes(engine.ground(made["id"]))
for name in ("natural", "hazards"):
    (start / f"{name}.png").write_bytes(engine.picture(made["id"], name))
print(out, f"{sum(p.stat().st_size for p in out.rglob('*') if p.is_file()) / 1e6:.1f} MB")
