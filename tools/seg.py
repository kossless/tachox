"""Cuts a page into tags and texts. Inline tags (<b>, <br>, links inside a sentence) stay inside the text."""
import re
def split(html):
    """[(is_text, piece)] ; inline tags stay inside the text piece"""
    # protect inline
    keep=[]
    def k(m): keep.append(m.group(0)); return f'\x01{len(keep)-1}\x02'
    h=re.sub(r'<script.*?</script>|<svg.*?</svg>|<!doctype html>',k,html,flags=re.S)
    h=re.sub(r'<span class="path">([^<]*)</span>','\x04\\1\x05',h)
    h=re.sub(r'<span class="x">X</span>','\x06',h)
    h=re.sub(r'(?<=[^>\s] )<a href="([^"]*)">([^<]*)</a>',lambda m:'\x07'+m.group(1)+'\x08'+m.group(2)+'\x0e',h)
    h=h.replace('<b>','\x0f').replace('</b>','\x10').replace('<br>','\x11')
    out=[]
    for p in re.split(r'(<[^>]*>|\x01\d+\x02)',h):
        out.append(p)
    def back(p):
        p=re.sub(r'\x01(\d+)\x02',lambda m:keep[int(m.group(1))],p)
        p=p.replace('\x04','<span class="path">').replace('\x05','</span>').replace('\x06','<span class="x">X</span>')
        p=re.sub('\x07([^\x08]*)\x08',r'<a href="\1">',p).replace('\x0e','</a>')
        return p.replace('\x0f','<b>').replace('\x10','</b>').replace('\x11','<br>')
    return out,back
