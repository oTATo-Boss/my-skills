"""Persistent character palettes and deterministic name matching; presentation only."""
import colorsys
import re
from collections import defaultdict

PALETTE = ('#F8D7E2','#D8E9FF','#D9F1DE','#F5E4B9','#E7DBF8','#D4F1EF',
           '#FADBC7','#DCE1F5','#E8F0C9','#F5DDF3','#CDE8EF','#F2E7D9',
           '#D8D4F4','#F4D8D2','#CFE9D0','#E6E1BD','#D3EDF9','#F2D6EB',
           '#E7D3C8','#D0E0EF','#E1F0DF','#F4E1CD','#E7DAEB','#D5E5D8')


def rgb(color):
    return tuple(int(color[i:i+2],16) for i in (1,3,5))


def luminance(color):
    def linear(c):
        c=c/255
        return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
    return sum(a*linear(c) for a,c in zip((.2126,.7152,.0722),rgb(color)))


def foreground(color):
    l=luminance(color)
    return '#000000' if (l+.05)/.05 >= 1.05/(l+.05) else '#FFFFFF'


def assign_colors(characters):
    """Assign only missing colors; keep previously persisted colors on subsequent edits."""
    used={c['color'].upper() for c in characters if 'color' in c}
    candidates=iter(PALETTE)
    n=0
    for c in characters:
        if 'color' in c:
            continue
        while True:
            color=next(candidates,None)
            if color is None:
                # A deterministic extended pastel palette; names remain essential at large cast sizes.
                h=(n*.618033988749895)%1
                sat=(.34,.48,.62)[(n//60)%3]
                light=(.80,.86,.74)[(n//180)%3]
                n+=1
                color='#'+''.join(f'{round(v*255):02X}' for v in colorsys.hls_to_rgb(h,light,sat))
                if n>10000: raise ValueError('角色过多，请显式指定额外角色颜色。')
            if color not in used: break
        c['color']=color
        used.add(color)
    return characters


class NameMatcher:
    def __init__(self, characters):
        aliases=defaultdict(set)
        for c in characters:
            for name in [c['name'], *c.get('aliases',[])]:
                aliases[name.casefold()].add(c['id'])
        self.aliases=aliases
        # Include ambiguous aliases in the regex so they are skipped as a whole rather than
        # falsely matching a shorter alias within them. Explicit IDs are always authoritative.
        names=sorted(aliases,key=lambda n:(-len(n),n))
        patterns=[]
        for n in names:
            left=r'(?<![A-Za-z0-9_])' if n[0].isascii() and n[0].isalnum() else ''
            right=r'(?![A-Za-z0-9_])' if n[-1].isascii() and n[-1].isalnum() else ''
            patterns.append(left+re.escape(n)+right)
        self.pattern=re.compile('|'.join(patterns),re.I) if patterns else None

    def spans(self,text):
        """Yield unchanged source segments, annotated with an ID only for unique exact names."""
        pos=0
        for m in self.pattern.finditer(text) if self.pattern else ():
            if m.start()>pos: yield text[pos:m.start()],None
            ids=self.aliases.get(m.group().casefold(),set())
            yield m.group(),next(iter(ids)) if len(ids)==1 else None
            pos=m.end()
        if pos<len(text): yield text[pos:],None
