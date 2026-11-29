"""Small, positive-only distribution hints for resolving close species scores."""

REGIONS = {
    "": "不限地区",
    "heilongjiang": "黑龙江",
    "jilin": "吉林",
    "shaanxi": "陕西",
    "qinghai": "青海",
    "sichuan": "四川",
    "yunnan": "云南",
    "guizhou": "贵州",
    "xizang": "西藏",
    "guangxi": "广西",
    "guangdong": "广东",
    "hainan": "海南",
    "hong-kong": "香港",
    "taiwan": "台湾",
}

# Partial, source-backed coverage. Unlisted species are neutral. See
# docs/sources/regional-prior.md for seasonal and geographic limitations.
_RANGES = {
    "fuscatus": "heilongjiang jilin guangxi guangdong hainan",
    "pulcher": "qinghai shaanxi sichuan xizang yunnan",
    "emeiensis": "shaanxi sichuan yunnan guizhou guangdong",
    "calciatilis": "guangxi",
    "hainanus": "hainan",
    "borealis": "taiwan",
    "proregulus": "hong-kong",
    "inornatus": "hong-kong yunnan",
}
_SUPPORT = {f"Phylloscopus {species}": frozenset(regions.split()) for species, regions in _RANGES.items()}


def prefer_regional(candidates, region, *, minimum_score, maximum_gap):
    """Swap only two close, already eligible leaders and leave model scores intact."""
    if not region or region not in REGIONS or len(candidates) < 2:
        return candidates, None
    first, second = candidates[:2]
    original, alternative = first["scientific_name"], second["scientific_name"]
    if (original not in _SUPPORT or region in _SUPPORT[original]
            or region not in _SUPPORT.get(alternative, ())
            or second["confidence"] < minimum_score
            or not 0 <= first["confidence"] - second["confidence"] <= maximum_gap):
        return candidates, None
    return [second, first, *candidates[2:]], {
        "region": region, "original_species": original, "selected_species": alternative,
        "original_score": first["confidence"], "selected_score": second["confidence"],
    }


def adjust_photo_species(rows, region):
    for row in rows:
        expert = row.get("specialist") or {}
        candidates = expert.get("top3") or ()
        if (row["gate_status"] != "willow" or not expert.get("is_willow") or len(candidates) < 2
                or not all(candidate.get("is_willow") for candidate in candidates[:2])
                or candidates[0]["scientific_name"] != expert["scientific_name"]):
            continue
        ranked, adjustment = prefer_regional(candidates, region, minimum_score=.20, maximum_gap=.04)
        if adjustment:
            winner = ranked[0]
            identity = {key: winner[key] for key in ("global_id", "common_name", "scientific_name", "confidence")}
            expert.update(identity, class_index=expert["class_order"].index(winner["scientific_name"]),
                          top3=ranked, regional_adjustment=adjustment, display_source="地区辅助排序")
