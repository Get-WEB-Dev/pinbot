import os
from . import config, graphics

SAMPLE = {
    "brand": config.BRAND_NAME,
    "headline": "Newborn Hospital Bag Checklist",
    "points": ["Pack comfy clothes for you and baby",
               "Bring your documents and birth plan",
               "Include nappies, wipes and baby blankets",
               "Add a car seat for the trip home"],
    "cta": "Save this checklist",
    "source": "Source: nhs.uk",
}

if __name__ == "__main__":
    os.makedirs("preview", exist_ok=True)
    for i, template in enumerate(graphics.TEMPLATES):
        palette = graphics.PALETTES[i % len(graphics.PALETTES)]["name"]
        path = f"preview/{template}-{palette}.png"
        with open(path, "wb") as f:
            f.write(graphics.render(SAMPLE, template, palette))
        print("saved", path)