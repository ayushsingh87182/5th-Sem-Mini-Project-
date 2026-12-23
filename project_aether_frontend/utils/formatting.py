"""Formatting helpers shared by dashboard panels."""
def human_duration(seconds):
    if seconds is None: return "N/A"
    seconds=max(0,int(seconds))
    days, rem=divmod(seconds,86400)
    hours, rem=divmod(rem,3600)
    minutes, secs=divmod(rem,60)
    if days: return f"{days}d {hours}h"
    if hours: return f"{hours}h {minutes}m"
    return f"{minutes}m {secs}s"

def risk_color(level):
    return {"critical":"#ff5263","high":"#ff8a4c","medium":"#f5c451","low":"#28c99a"}.get(str(level).lower(),"#8ca3b8")

def pct(value):
    try: return f"{float(value)*100:.0f}%"
    except (TypeError,ValueError): return "N/A"
