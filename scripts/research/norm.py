import re
import unicodedata


def norm(s):
    s=unicodedata.normalize('NFKD',str(s or '')).encode('ascii','ignore').decode().lower().replace('&',' and '); s=re.sub(r"[’'`.]",'',s); s=re.sub(r'[^a-z0-9]+',' ',s)
    return ' '.join(w for w in s.split() if w not in('the','nyc','inc','llc','corp','new','york','ny')) 
