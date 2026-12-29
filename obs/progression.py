"""Conservative campaign readout; no guesses about numeric karma thresholds."""
from chapters import CHAPTER_ORDER, CONFIRMED, PROVISIONAL, normalize

# Verified IDs from the two local Steam achievement schemas.
# A positive marker is recorded in the supplied good-outcome save and P04
# reports. Missing markers have not yet been validated on bad-outcome saves.
COMPANIONS=(('d1','Duke','Wolga','m3/06_bridge'),
            ('d2','Damir','Kaspische Wüste','m3/08_desert'),
            ('a3','Aljoscha / Alyosha','Taiga','m3/12_valley'))

LABELS={'positive':'Positiver Marker','missing':'Marker fehlt',
        'pending':'Noch offen','active':'In Arbeit','unknown':'Nicht lesbar',
        'conflict':'Marker vor Kapitel'}

def marker_presence(data,key):
    """Use only the verified entry list, not account-wide Steam stats."""
    if not data.get('valid'):return None
    entries=data.get('entries')
    if not isinstance(entries,list):return None
    found=False
    unknown=False
    for e in entries:
        name=e.get('name')
        if not isinstance(name,str) or not name:
            unknown=True
        elif name==key:
            found=True
    if found:return True
    return None if unknown or data.get('unresolved',0) else False

def summarize(sample):
    """Summarize positive evidence, keeping absent and unresolved distinct."""
    level=sample.get('level',{})
    raw=normalize(level.get('raw'))
    known=(sample.get('stable') and sample.get('points',{}).get('valid')
           and level.get('valid') and raw in CHAPTER_ORDER
           and (raw in CONFIRMED or raw in PROVISIONAL))
    # No prediction at the main menu, DLC, unknown maps, or unstable reads.
    ach=sample.get('achievement_data',{}) if known else {}
    pos=CHAPTER_ORDER.index(raw) if known else None
    rows=[]
    for key,name,region,chapter in COMPANIONS:
        present=marker_presence(ach,key)
        at=CHAPTER_ORDER.index(chapter)
        if present is True:
            status='positive' if pos>=at else 'conflict'
        elif present is None:
            status='unknown'
        elif pos==at:
            status='active'
        elif pos<at:
            status='pending'
        else:
            status='missing'
        rows.append(dict(key=key,name=name,region=region,present=present,status=status))
    positive=sum(r['status']=='positive' for r in rows)
    # "missing" is not equivalent to a proven negative story outcome.
    missing=sum(r['status']=='missing' for r in rows)
    conflict=any(r['status']=='conflict' for r in rows)
    future=sum(r['status'] in ('pending','active','unknown') for r in rows)
    good,bad,full=(marker_presence(ach,k) for k in ('all_good','all_bad','full_band'))
    if (good and bad) or (full and bad):
        ending='conflict'
    elif good or bad or full:
        ending='good' if good else 'bad' if bad else 'full'
        # An ending marker before Finale is inconsistent with our test model.
        if ending in ('good','bad') and pos!=len(CHAPTER_ORDER)-1:ending='conflict'
    else:
        ending=None
    valid=bool(known and ach.get('valid') and not conflict and ending!='conflict')
    if not valid:
        prediction='Nicht auswertbar'
    elif ((ending=='bad' and positive>=2) or (ending=='good' and positive<2)
          or (ending=='full' and positive!=3)):
        prediction='Widersprüchliche Marker · bitte prüfen'
    elif ending=='good':
        prediction='Gutes Ende: Endmarker erkannt'
    elif ending=='bad':
        prediction='Schlechtes Ende: Endmarker erkannt'
    elif ending=='full':
        prediction='Volle Kraft: Endmarker erkannt'
    elif positive>=2:
        prediction='Gutes Ende voraussichtlich gesichert'
    elif positive+future<2:
        prediction='Gutes Ende laut Markerstand gefährdet'
    else:
        prediction=f'Noch {2-positive} positive Begleiter-Marker nötig'
    return {'valid':valid,'positive':positive,'missing':missing,'future_or_unknown':future,
            'rows':rows,'ending_marker':ending,'prediction':prediction,
            'warning':'Prognose nach Markern; fehlende Marker bei schlechten Kapitelenden noch nicht validiert.'}
