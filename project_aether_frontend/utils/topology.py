"""Pure SVG renderer for the seven-node MPLS topology."""
import html

COORDS = {
    "pe1": (110, 105), "p1": (350, 105), "pe2": (590, 105),
    "ce-branch1": (55, 260), "ce-branch2": (195, 260),
    "ce-hub": (505, 260), "ce-dc": (645, 260),
}


def topology_svg(data, compact=False):
    width, height = (700, 320) if compact else (760, 390)
    out = [f'<svg viewBox="0 0 {width} {height}" class="topology-svg" role="img" aria-label="Seven node MPLS topology">']
    for link in (data or {}).get("links", []):
        start, end = COORDS.get(link.get("source")), COORDS.get(link.get("target"))
        if not start or not end:
            continue
        health = str(link.get("health", "healthy")).lower()
        color = {"healthy": "#13b98b", "warning": "#e8aa35", "critical": "#e34c62"}.get(health, "#9aa9b8")
        out.append(f'<line x1="{start[0]}" y1="{start[1]}" x2="{end[0]}" y2="{end[1]}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>')
        out.append(f'<circle cx="{(start[0]+end[0])/2}" cy="{(start[1]+end[1])/2}" r="4" fill="{color}"/>')
    for node in (data or {}).get("nodes", []):
        node_id = node.get("id")
        x, y = COORDS.get(node_id, (350, 180))
        label = html.escape(str(node.get("label", node_id or "NODE")))
        out.append(f'<rect x="{x-42}" y="{y-18}" width="84" height="36" rx="10" fill="#087f70" stroke="#26c7a1" stroke-width="1.2"/>')
        out.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="650">{label}</text>')
    out.append('</svg>')
    return ''.join(out)
