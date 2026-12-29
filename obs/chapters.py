"""Exact map identifiers from the inspected executable and runtime observations."""
# These entries were checked in the user's P02, P03 and P04 live reports.
CONFIRMED = {
    'm3/05_winter': 'Winter / Winter',
    'm3/06_bridge': 'Volga / Die Wolga',
    'm3/06_spring': 'Spring / Frühling',
    'm3/07_yamantau': 'Yamantau / Yamantau',
    'm3/08_desert': 'Caspian / Die Kaspische Wüste',
    'm3/08_summer': 'Summer / Sommer',
    'm3/12_valley': 'Taiga / Die Taiga',
    'm3/13_deadcity': 'Dead City / Die tote Stadt',
    'm3/14_outro': 'Finale / Finale',
}
# The remaining identifiers are exact literals found in the same EXE.
# Their associations have not yet been measured in-game.
PROVISIONAL = {
    'm3/01_dead_moscow': 'Moscow / Moskau',
    'm3/12_autumn': 'Autumn / Herbst',
}
CHAPTER_ORDER = ('m3/01_dead_moscow','m3/05_winter','m3/06_bridge','m3/06_spring',
                 'm3/07_yamantau','m3/08_desert','m3/08_summer','m3/12_valley',
                 'm3/12_autumn','m3/13_deadcity','m3/14_outro')
REGIONAL = frozenset(('m3/06_bridge','m3/08_desert','m3/12_valley'))

def normalize(raw):
    return raw.replace('\\','/').lower() if isinstance(raw,str) else ''

def chapter_info(level):
    if not level.get('valid'):
        return ('Nicht erkannt',False,False)
    key=normalize(level.get('raw'))
    if key in CONFIRMED:
        return (CONFIRMED[key],True,key in REGIONAL)
    if key in PROVISIONAL:
        return (PROVISIONAL[key]+' (vorläufig)',False,False)
    return ('Unbekannt: '+str(level.get('raw','')),False,False)
