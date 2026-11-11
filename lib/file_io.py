import re
from typing import List, Tuple
from .voronoi import Point, Edge

def parse_input_file(filepath: str) -> List[List[Point]]:
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

    clean_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if '#' in line:
            line = line.split('#')[0].strip()
            if not line:
                continue
        clean_lines.append(line)

    datasets: List[List[Point]] = []

    has_p_prefix = any(re.match(r'^[Pp]\s+[-+]?\d+', l) for l in clean_lines)
    if has_p_prefix:
        pts = []
        for l in clean_lines:
            m = re.match(r'^[Pp]\s+([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)', l)
            if m:
                pts.append(Point(float(m.group(1)), float(m.group(2))))
        if pts:
            datasets.append(pts)
        return datasets

    tokens = []
    for l in clean_lines:
        parts = l.split()
        for p in parts:
            try:
                val = float(p)
                tokens.append(val)
            except ValueError:
                pass

    if not tokens:
        return []

    idx = 0
    t_len = len(tokens)
    parsed_structured = False
    temp_datasets = []

    while idx < t_len:
        count = int(tokens[idx])
        if count == 0:
            parsed_structured = True
            break
        if count > 0 and idx + 1 + count * 2 <= t_len:
            cur_pts = []
            for i in range(count):
                x = tokens[idx + 1 + i * 2]
                y = tokens[idx + 1 + i * 2 + 1]
                cur_pts.append(Point(x, y))
            idx += 1 + count * 2
            temp_datasets.append(cur_pts)
            parsed_structured = True
        else:
            parsed_structured = False
            break

    if parsed_structured and temp_datasets:
        return temp_datasets

    pts = []
    i = 0
    while i + 1 < len(tokens):
        pts.append(Point(tokens[i], tokens[i + 1]))
        i += 2
    if pts:
        return [pts]
    return []


def format_output_data(points: List[Point], edges: List[Edge]) -> str:
    unique_int_pts = set()
    for p in points:
        unique_int_pts.add((round(p.x), round(p.y)))
    sorted_int_pts = sorted(list(unique_int_pts), key=lambda pt: (pt[0], pt[1]))

    int_edges = []
    seen_edges = set()
    for e in edges:
        x1, y1, x2, y2 = round(e.x1), round(e.y1), round(e.x2), round(e.y2)
        if x1 == x2 and y1 == y2:
            continue

        if (x1 > x2) or (x1 == x2 and y1 > y2):
            x1, y1, x2, y2 = x2, y2, x1, y1

        edge_tuple = (x1, y1, x2, y2)
        if edge_tuple not in seen_edges:
            seen_edges.add(edge_tuple)
            int_edges.append(edge_tuple)

    int_edges.sort(key=lambda t: (t[0], t[1], t[2], t[3]))

    lines = []
    for px, py in sorted_int_pts:
        lines.append(f"P {px} {py}")

    for x1, y1, x2, y2 in int_edges:
        lines.append(f"E {x1} {y1} {x2} {y2}")

    return "\n".join(lines)


def write_output_file(filepath: str, points: List[Point], edges: List[Edge]):
    content = format_output_data(points, edges)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content + "\n")


def parse_output_file(filepath: str) -> Tuple[List[Point], List[Edge]]:
    points = []
    edges = []
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 3 and parts[0].upper() == 'P':
                try:
                    px = float(parts[1])
                    py = float(parts[2])
                    points.append(Point(px, py))
                except ValueError:
                    continue
            elif len(parts) >= 5 and parts[0].upper() == 'E':
                try:
                    x1 = float(parts[1])
                    y1 = float(parts[2])
                    x2 = float(parts[3])
                    y2 = float(parts[4])
                    edges.append(Edge(x1, y1, x2, y2))
                except ValueError:
                    continue
    return points, edges
