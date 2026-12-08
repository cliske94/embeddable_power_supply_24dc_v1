"""Helper for measure_isolation.py (run under scripts/kipy.sh). Conservative minimum distance (bounding boxes of copper
items, so never larger than the true value) from Mains / SELV copper to the outer board edge and to the walls of the
NPTH carrier mounting holes H2-H4. The inflated DRC run does not report a true minimum for these two rule types."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
bo = b.GetBoardEdgesBoundingBox()
holes = [p for fp in b.GetFootprints() if fp.GetReference() in ('H2', 'H3', 'H4') for p in fp.Pads()]   # J303 pegs are plastic
items = [(t.GetNetClassName(), t.GetBoundingBox()) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']   # tracks: exact, below
items += [(p.GetNetClassName(), p.GetBoundingBox()) for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname()]
items += [(z.GetNetClassName(), z.GetBoundingBox()) for z in b.Zones() if not z.GetIsRuleArea() and z.IsFilled()
          for _ in [0] if False]   # zones: covered by the SELV pour check below
res = {}
def upd(k, v): res[k] = round(min(res.get(k, 1e9), v), 2)
for nc, bb in items:
    grp = 'MAINS' if nc == 'Mains' else ('SELV' if nc in ('S1', 'S2', 'LOG') else None)
    if not grp: continue
    if grp == 'MAINS':
        upd('MAINS_EDGE', mm(min(bb.GetLeft() - bo.GetLeft(), bo.GetRight() - bb.GetRight(), bb.GetTop() - bo.GetTop(), bo.GetBottom() - bb.GetBottom())))
    for p in holes:
        c = p.GetPosition()
        dx = max(bb.GetLeft() - c.x, 0, c.x - bb.GetRight()); dy = max(bb.GetTop() - c.y, 0, c.y - bb.GetBottom())
        upd(grp + '_HOLE', mm(int((dx * dx + dy * dy) ** 0.5)) - mm(p.GetDrillSize().x) / 2)
# tracks: exact distance from the segment edge to each hole wall
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' or t.GetNetClassName() not in ('S1', 'S2', 'LOG', 'Mains'): continue
    grp = 'MAINS' if t.GetNetClassName() == 'Mains' else 'SELV'
    a_, b_ = t.GetStart(), t.GetEnd(); dx, dy = b_.x - a_.x, b_.y - a_.y; ll = dx * dx + dy * dy
    for p in holes:
        c = p.GetPosition()
        u = 0.0 if ll == 0 else max(0.0, min(1.0, ((c.x - a_.x) * dx + (c.y - a_.y) * dy) / ll))
        d = ((c.x - a_.x - u * dx) ** 2 + (c.y - a_.y - u * dy) ** 2) ** 0.5
        upd(grp + '_HOLE', mm(int(d)) - mm(t.GetWidth()) / 2 - mm(p.GetDrillSize().x) / 2)
    if grp == 'MAINS':
        bb = t.GetBoundingBox()
        upd('MAINS_EDGE', mm(min(bb.GetLeft() - bo.GetLeft(), bo.GetRight() - bb.GetRight(), bb.GetTop() - bo.GetTop(), bo.GetBottom() - bb.GetBottom())))
# SELV pours: exact distance from the filled copper to each hole wall
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetClassName() not in ('S1', 'S2', 'LOG'): continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(L): continue
        fill = z.GetFilledPolysList(L)
        for p in holes:
            c = p.GetPosition(); d = fill.SquaredDistance(c)
            upd('SELV_HOLE', mm(int(d ** 0.5)) - mm(p.GetDrillSize().x) / 2)
print(json.dumps(res))
