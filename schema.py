"""Single, machine-readable registry for data dictionary and feature groups."""
from dataclasses import dataclass, asdict
from typing import Any

@dataclass(frozen=True)
class Feature:
    name: str
    group: str
    meaning: str
    formula: str
    dtype: str = 'number'
    unit: str = 'count'
    scope: str = 'body'
    status: str = 'computed'
    limitation: str = ''
    alias_of: str = ''
    source: str = 'Operational definition, pipeline v2'
    missing: str = 'Blank = unavailable/undefined; zero = observed absence'

REGISTRY: dict[str,Feature] = {}
def feature(name: str, group: str, meaning: str, formula: str, **kw: Any) -> str:
    f=Feature(name,group,meaning,formula,**kw)
    if name in REGISTRY and REGISTRY[name]!=f: raise ValueError('Conflicting definition: '+name)
    REGISTRY[name]=f
    return name

def catalog() -> list[dict]:
    return [asdict(x) for x in REGISTRY.values()]
