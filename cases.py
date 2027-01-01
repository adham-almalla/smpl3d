#!/usr/bin/env python3
"""Writes the test cases: each tool on a design whose answer is known."""
import json, math
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
T = HERE + '/package/tests/'
os.makedirs(T, exist_ok=True)
for n in ('bodies', 'sketch'): shutil.copy(f'{HERE}/tests/{n}.sc', T)
def case(n, entry, params, v, count=1, design=None):
    d = {'entry': entry, 'params': params, 'expect': {'model': {'body_count': count, 'total': {'volume_mm3': v}}}}
    if design: d['design'] = design + '.sc'
    json.dump(d, open(f'{T}{n}.json', 'w'), indent=1)
B = lambda n: {'type': 'body', 'name': n}
F = lambda i, *p: {'type': 'face', 'body': 'A', 'index': i, 'point': p}
A = {'type': 'profile', 'sketch': 1, 'index': 0}
pi = math.pi
case('box', 'box', {'length': 40, 'width': 30, 'height': 20}, 24000)
case('box-cut', 'box', {'length': 10, 'width': 10, 'height': 20, 'at': [{'type': 'vertex', 'body': 'A', 'point': [10, 10, 0]}], 'result': 'cut'}, 24000 + 8000 - 2000, 2, 'bodies')
case('cylinder', 'cylinder', {'diameter': 20, 'height': 20}, 2000 * pi)
case('sphere', 'sphere', {'diameter': 20}, 4000 / 3 * pi)
for n, p in (('rectangle', {'plane': 'XZ', 'width': 40, 'height': 20, 'offset': 5}), ('circle', {'plane': 'XY', 'diameter': 20, 'offset': 0}), ('polygon', {'plane': 'YZ', 'sides': 6, 'diameter': 20, 'offset': 0})):
    json.dump({'entry': n, 'params': p, 'expect': {'model': {'body_count': 0}}}, open(f'{T}{n}.json', 'w'), indent=1)
case('extrude', 'extrude', {'profiles': [A], 'distance': 10, 'symmetric': False, 'result': 'auto'}, 8000, 1, 'sketch')
case('extrude-both', 'extrude', {'profiles': [A], 'distance': 10, 'symmetric': True, 'result': 'new'}, 8000, 1, 'sketch')
case('extrude-face', 'extrude', {'profiles': [F(0, 5, 5, 20)], 'distance': 10, 'symmetric': False, 'result': 'join'}, 44000, 2, 'bodies')
E8 = {'type': 'edge', 'body': 'A', 'index': 8, 'point': [0, 0, 10]}
case('fillet', 'fillet', {'edges': [E8], 'radius': 2}, 32000 - (80 - 20 * pi), 2, 'bodies')
case('chamfer', 'chamfer', {'edges': [E8], 'distance': 1}, 32000 - 10, 2, 'bodies')
case('revolve', 'revolve', {'profiles': [A], 'axis': [{'type': 'external_sketch_curve', 'sketch': 1, 'id': 'l1'}], 'angle': 360, 'result': 'new'}, 16000 * pi, 1, 'sketch')
case('offset', 'offset', {'faces': [F(0, 5, 5, 20)], 'distance': 2}, 24000 + 2400 + 8000, 2, 'bodies')
case('shell', 'shell', {'faces': [F(0, 5, 5, 20)], 'thickness': 2}, 24000 - 36 * 26 * 18 + 8000, 2, 'bodies')
case('hole', 'hole', {'at': [F(0, 10, 10, 20)], 'diameter': 5, 'through': True}, 32000 - 6.25 * pi * 20, 2, 'bodies')
case('hole-deep', 'hole', {'at': [F(0, 10, 10, 20)], 'diameter': 5, 'through': False, 'depth': 10}, 32000 - 62.5 * pi, 2, 'bodies')
M = {'x': 0, 'y': 0, 'z': 0, 'angle': 0, 'axis': 'Z', 'copy': False}
case('move', 'move', {**M, 'bodies': [B('A')], 'x': 100}, 32000, 2, 'bodies')
case('move-copy', 'move', {**M, 'bodies': [B('A')], 'angle': 90, 'copy': True}, 56000, 3, 'bodies')
case('scale', 'scale', {'bodies': [B('A')], 'factor': 2}, 192000 + 8000, 2, 'bodies')
case('mirror', 'mirror', {'bodies': [B('A')], 'plane': 'YZ', 'join': True}, 48000 + 8000, 2, 'bodies')
case('mirror-face', 'mirror', {'bodies': [B('A')], 'plane': 'YZ', 'face': [F(0, 5, 5, 20)], 'join': False}, 56000, 3, 'bodies')
case('pattern', 'pattern', {'bodies': [B('B')], 'axis': 'X', 'count': 3, 'spacing': 50}, 24000 + 24000, 4, 'bodies')
case('circular', 'circular', {'bodies': [B('B')], 'axis': 'Z', 'count': 4, 'angle': 360}, 24000 + 32000, 5, 'bodies')
K = {'target': [B('A')], 'tools': [B('B')], 'keep': False}
case('union', 'union', K, 28000 + 0, 1, 'bodies')
case('subtract', 'subtract', K, 20000, 1, 'bodies')
case('intersect', 'intersect', {**K, 'keep': True}, 4000 + 8000, 2, 'bodies')
case('look', 'look', {'bodies': [B('A')], 'colour': '#0090ff'}, 32000, 2, 'bodies')
json.dump({'entry': 'extrude', 'ui_event': {'panel': 'tools', 'event': 'press', 'path': 'extrude', 'row': None, 'value': None}, 'expect': {'error': 'any'}}, open(T + 'panel.json', 'w'), indent=1)
