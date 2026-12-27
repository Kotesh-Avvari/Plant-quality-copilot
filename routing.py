"""Auto-routing: abnormality -> line owner + quality lead by org chart.
Current routing (2026-12-27): every role on every line routes to
Kotesh Avvari <avvari.kotesh@ranegroup.com> and Bharath K <k.bharath-contr@ranegroup.com>.
Replace per-role lists when the full org chart is supplied."""
KOTESH="avvari.kotesh@ranegroup.com"
BHARATH="k.bharath-contr@ranegroup.com"
EVERYONE=[KOTESH,BHARATH]
OWNERS={"SPR4.1":list(EVERYONE),"SPR8":list(EVERYONE),"FS1":list(EVERYONE),"ESA4.0":list(EVERYONE)}
LEAD=list(EVERYONE)
QUALITY_ENGINEER=list(EVERYONE)
QUALITY_MANAGER=list(EVERYONE)
ADMIN=list(EVERYONE)
def recipients(line,rate,limit=2.0):
    if rate<=limit:
        return []
    seen,out=set(),[]
    for e in OWNERS.get(line,EVERYONE)+LEAD:
        if e not in seen:
            seen.add(e);out.append(e)
    return out
