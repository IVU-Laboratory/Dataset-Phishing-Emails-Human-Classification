"""Project internally calculated engine values to the explicitly selected output schema."""
def subset(rows,names):
    if not rows: return []
    for i,row in enumerate(rows):
        missing=set(names)-set(row)
        if missing:raise KeyError(f'Missing requested feature(s) in row {i}: {sorted(missing)}')
    return [{key:row[key] for key in names} for row in rows]
