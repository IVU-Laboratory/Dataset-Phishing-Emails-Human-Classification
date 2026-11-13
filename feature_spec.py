"""Versioned, manually curated feature-name schema. The master list is feature_groups.json."""
import json
from pathlib import Path
GROUPS=json.loads((Path(__file__).parent/'feature_groups.json').read_text(encoding='utf-8'))
NAMES=[c for items in GROUPS.values() for c in items]
assert len(NAMES)==len(set(NAMES))
