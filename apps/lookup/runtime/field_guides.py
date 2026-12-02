"""Curated device, rules and server selection guides shared with the static sites."""
import json
from pathlib import Path
import unicodedata

ORIGIN = "https://fanqiang.guide"
GUIDES = {g["slug"]: g for g in json.loads(Path(__file__).with_name("field-guides.json").read_bytes())["guides"]}

def guide_index(g):
    slug = g["slug"]
    return {"id": "guide-" + slug, "title": g["title"], "summary": g["summary"],
            "url": ORIGIN + "/guides/" + slug + ".html", "resource_uri": "fanqiang://guides/" + slug,
            "checked_at": g["published_at"]}

def matching_guides(query):
    text = unicodedata.normalize("NFKC", query).casefold().strip()
    if not text:
        return []
    return [guide_index(g) for g in GUIDES.values()
            if any(unicodedata.normalize("NFKC", term).casefold() in text for term in [g["slug"], *g["keywords"]])]

def guide_payload(slug):
    return {**guide_index(GUIDES[slug]), **GUIDES[slug], "verification_scope": "first_party_documentation",
            "hardware_tested": False}
