"""Minimal derived OBS data; no chapter IDs, achievements, tasks or memory addresses in HTTP."""
from chapters import CHAPTER_ORDER, normalize
from progression import summarize, marker_presence
import time, threading

TARGETS={'m3/06_bridge':1,'m3/08_desert':70,'m3/12_valley':16}
EMPTY={'connected':False,'score':None,'target':None,'estimated':False,'chapters':None}
def sample_values(sample):
    if not sample or not sample.get('stable'):
        return dict(EMPTY)
    level=sample.get('level',{});pts=sample.get('points',{})
    key=normalize(level.get('raw'))
    if not level.get('valid') or not pts.get('valid') or key not in CHAPTER_ORDER:
        return dict(EMPTY)
    records=pts.get('records')
    if not isinstance(records,list) or any(type(r.get('points')) is not int for r in records):
        return dict(EMPTY)
    values=[r['points'] for r in records]
    # Match the M06 regional-transition pulse rejection.
    if values and ((key in ('m3/06_bridge','m3/12_valley') and all(v in (-1,1) for v in values))
                   or (key=='m3/08_desert' and all(v in (-50,-5,5,10) for v in values))):
        return dict(EMPTY)
    progress=summarize(sample)
    ach=sample.get('achievement_data',{})
    complete=(progress['valid'] and not progress['prediction'].startswith('Widersprüchliche')
              and all(marker_presence(ach,k) is not None for k in ('d1','d2','a3')))
    target=TARGETS.get(key)
    return dict(connected=True,score=sum(values) if target is not None else None,target=target,
                estimated=key=='m3/08_desert',chapters=progress['positive'] if complete else None)

class Debounce:
    def __init__(self): self.key=None;self.since=0
    def accept(self,sample,pid,now):
        state=sample_values(sample)
        key=(pid, sample.get('chain',{}).get('player'),normalize(sample.get('level',{}).get('raw'))) if state['connected'] else None
        if key is None:
            self.key=None
            return dict(EMPTY)
        if key!=self.key:
            self.key=key;self.since=now
        return state if now-self.since>=2.5 else dict(EMPTY)
