"""Downloads the CC0 PBR texture sets the city uses from Poly Haven.

    python3 tools/textures/fetch_polyhaven.py

Writes assets/textures/pbr/<name>/{albedo,normal,arm}.jpg:
  albedo = diffuse colour (2k), normal = OpenGL normal map (2k),
  arm = AO (R) / roughness (G) / metallic (B) (1k).
All Poly Haven assets are CC0 (public domain): https://polyhaven.com/license
Re-running skips sets that are already there.
"""
import io, json, os, urllib.request
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "textures", "pbr")
API = "https://api.polyhaven.com/files/"
UA = {"User-Agent": "night-city-texture-fetch"}

# game name -> Poly Haven asset id
SETS = {
    "asphalt": "asphalt_02",
    "paving": "concrete_pavers_02",
    "cobble": "cobblestone_floor_08",
    "plaza_tiles": "large_grey_tiles",
    "concrete": "concrete_floor_02",
    "grass": "leafy_grass",
    "roof_gravel": "gravel_concrete",
    # facades
    "plaster": "painted_plaster_wall",
    "brick": "brick_wall_02",
    "concrete_panels": "concrete_panels",
    "concrete_wall": "concrete_slab_wall_02",
    # props / roofs / trims
    "roof_tiles": "grey_roof_tiles_02",
    "metal": "metal_plate",
    "corrugated": "corrugated_iron_02",
    "wood": "brown_planks_05",
}
MAPS = {"albedo": ("Diffuse", "2k"), "normal": ("nor_gl", "2k"), "arm": ("arm", "1k")}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def main():
    credits = ["# PBR textures", "", "From Poly Haven (https://polyhaven.com), CC0 public domain.", ""]
    for name, asset in SETS.items():
        d = os.path.join(OUT, name)
        credits.append(f"- `{name}/`: [{asset}](https://polyhaven.com/a/{asset})")
        if all(os.path.exists(os.path.join(d, m + ".jpg")) for m in MAPS):
            continue
        os.makedirs(d, exist_ok=True)
        files = json.loads(get(API + asset))
        for m, (key, res) in MAPS.items():
            if os.path.exists(os.path.join(d, m + ".jpg")):
                continue
            if key == "arm" and "arm" not in files:
                # some sets have no packed map: build it from AO + roughness
                ao = Image.open(io.BytesIO(get(files["AO"][res]["jpg"]["url"]))).convert("L")
                ro = Image.open(io.BytesIO(get(files["Rough"][res]["jpg"]["url"]))).convert("L").resize(ao.size)
                img = Image.merge("RGB", (ao, ro, Image.new("L", ao.size, 0)))
            else:
                img = Image.open(io.BytesIO(get(files[key][res]["jpg"]["url"]))).convert("RGB")
            img.save(os.path.join(d, m + ".jpg"), quality=88)
            print(name, m, img.size)
    with open(os.path.join(OUT, "CREDITS.md"), "w") as f:
        f.write("\n".join(credits) + "\n")


if __name__ == "__main__":
    main()
