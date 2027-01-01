#!/usr/bin/env python3
"""Writes package/: the manifest, icons, colour swatches and themes. The tools are in TOOLS."""
import json, os, shutil, struct, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/package'
ICONS = HERE + '/icons/'
VERSION = '1.0.0'
for d in ('icons', 'swatches'):
    shutil.rmtree(f'{OUT}/{d}', ignore_errors=True); os.makedirs(f'{OUT}/{d}')

def num(title, default, unit='mm', low=None, **k):
    f = {'type': 'number', 'title': title, 'default': default}
    if unit: f['unit'] = unit
    if low is not None: f['minimum'] = low
    return {**f, **k}
def count(title, default, low=2): return {'type': 'integer', 'title': title, 'default': default, 'minimum': low, 'maximum': 200}
def pick(title, *accept, most=None, least=1):
    f = {'type': 'array', 'title': title, 'x-solidcraft-selection': {'version': 1, 'accept': list(accept)}}
    if least: f['minItems'] = least
    if most: f['maxItems'] = most
    return f
def choice(title, default, *options):
    return {'type': 'string', 'title': title, 'default': default, 'oneOf': [{'const': c, 'title': t} for c, t in options]}
def tick(title, default=False): return {'type': 'boolean', 'title': title, 'default': default}
NEW = [('new', 'New Body'), ('join', 'Join'), ('cut', 'Cut'), ('intersect', 'Intersect')]
def result(default='new', auto=False): return choice('Result', default, *([('auto', 'Automatic')] if auto else []), *NEW)
PLANE = choice('Plane', 'XY', ('XY', 'Top'), ('XZ', 'Front'), ('YZ', 'Right'))
AXIS = lambda d='Z': choice('Axis', d, ('X', 'X'), ('Y', 'Y'), ('Z', 'Z'))
AT = pick('Place At', 'vertex', 'face', most=1, least=0)
BODIES = pick('Bodies', 'body')
SWATCHES = [('#c9ccd1', 'Grey'), ('#f2f2f2', 'White'), ('#2b2d31', 'Black'), ('#e5484d', 'Red'), ('#f76b15', 'Orange'), ('#ffc53d', 'Yellow'), ('#30a46c', 'Green'), ('#0090ff', 'Blue'), ('#8e4ec6', 'Purple'), ('#a07553', 'Brown')]

# group, entry, label, icon, fields (those with minItems are required)
TOOLS = [
    ('Sketch', 'rectangle', 'Rectangle', 'rect_center', {'plane': PLANE, 'width': num('Width', 40, low=0.001), 'height': num('Height', 20, low=0.001), 'offset': num('Offset', 0)}),
    ('Sketch', 'circle', 'Circle', 'circle', {'plane': PLANE, 'diameter': num('Diameter', 20, low=0.001), 'offset': num('Offset', 0)}),
    ('Sketch', 'polygon', 'Polygon', 'polygon', {'plane': PLANE, 'sides': count('Sides', 6, 3), 'diameter': num('Diameter', 20, low=0.001), 'offset': num('Offset', 0)}),
    ('Model', 'extrude', 'Extrude', 'extrude', {'profiles': pick('Areas', 'profile', 'face'), 'distance': num('Distance', 10), 'symmetric': tick('Both Sides'), 'result': result('auto', True)}),
    ('Model', 'revolve', 'Revolve', 'revolve', {'profiles': pick('Areas', 'profile'), 'axis': pick('Axis', 'sketch_curve', 'edge', most=1), 'angle': num('Angle', 360, 'deg'), 'result': result()}),
    ('Model', 'fillet', 'Fillet', 'fillet', {'edges': pick('Edges', 'edge'), 'radius': num('Radius', 2, low=0.001)}),
    ('Model', 'chamfer', 'Chamfer', 'chamfer', {'edges': pick('Edges', 'edge'), 'distance': num('Distance', 1, low=0.001)}),
    ('Model', 'shell', 'Shell', 'shell', {'faces': pick('Open Faces', 'face'), 'thickness': num('Thickness', 2, low=0.001)}),
    ('Model', 'offset', 'Offset Face', 'offset_face', {'faces': pick('Faces', 'face'), 'distance': num('Distance', 2)}),
    ('Model', 'hole', 'Hole', 'hole', {'at': pick('Centres', 'vertex', 'face'), 'diameter': num('Diameter', 5, low=0.001), 'through': tick('Through', True), 'depth': num('Depth', 10, low=0.001, **{'x-solidcraft-visible-when': {'field': 'through', 'eq': False}})}),
    ('Transform', 'move', 'Move', 'move', {'bodies': BODIES, 'x': num('X', 0), 'y': num('Y', 0), 'z': num('Z', 0), 'angle': num('Rotate', 0, 'deg'), 'axis': AXIS(), 'copy': tick('Copy')}),
    ('Transform', 'scale', 'Scale', 'scale', {'bodies': BODIES, 'factor': num('Factor', 2, None, 0.001)}),
    ('Transform', 'mirror', 'Mirror', 'mirror', {'bodies': BODIES, 'plane': choice('Plane', 'YZ', ('YZ', 'Left / Right'), ('XZ', 'Front / Back'), ('XY', 'Top / Bottom')), 'face': pick('Or Face', 'face', most=1, least=0), 'join': tick('Join')}),
    ('Transform', 'pattern', 'Pattern', 'pattern_rect', {'bodies': BODIES, 'axis': AXIS('X'), 'count': count('Count', 3), 'spacing': num('Spacing', 50)}),
    ('Transform', 'circular', 'Circular Pattern', 'pattern_circ', {'bodies': BODIES, 'axis': AXIS(), 'count': count('Count', 6), 'angle': num('Angle', 360, 'deg')}),
    ('Combine', 'union', 'Union', 'combine', {'target': pick('Body', 'body', most=1), 'tools': pick('Add', 'body'), 'keep': tick('Keep Tools')}),
    ('Combine', 'subtract', 'Subtract', 'cut', {'target': pick('Body', 'body', most=1), 'tools': pick('Remove', 'body'), 'keep': tick('Keep Tools')}),
    ('Combine', 'intersect', 'Intersect', 'intersect', {'target': pick('Body', 'body', most=1), 'tools': pick('With', 'body'), 'keep': tick('Keep Tools')}),
    ('Bodies', 'box', 'Box', 'box', {'length': num('Length', 40, low=0.001), 'width': num('Width', 30, low=0.001), 'height': num('Height', 20, low=0.001), 'at': AT, 'result': result()}),
    ('Bodies', 'cylinder', 'Cylinder', 'cylinder', {'diameter': num('Diameter', 20, low=0.001), 'height': num('Height', 20, low=0.001), 'at': AT, 'result': result()}),
    ('Bodies', 'sphere', 'Sphere', 'sphere', {'diameter': num('Diameter', 20, low=0.001), 'at': AT, 'result': result()}),
    ('Look', 'look', 'Look', 'appearance', {'bodies': BODIES, 'colour': {'type': 'string', 'title': 'Colour', 'default': SWATCHES[0][0], 'oneOf': [{'const': h, 'title': n, 'x-solidcraft-swatch': f'swatches/{n.lower()}.png'} for h, n in SWATCHES]}}),
]
COMMANDS = ['sketch.create', 'sketch.rectangle.center', 'sketch.circle.center', 'sketch.polygon.inscribed', 'sketch.finish',
    'solid.extrude', 'solid.revolve', 'solid.fillet', 'solid.chamfer', 'solid.shell', 'solid.offset_face', 'solid.hole', 'solid.move',
    'solid.scale', 'solid.mirror', 'solid.pattern.rectangular', 'solid.pattern.circular', 'solid.combine', 'solid.box', 'solid.cylinder',
    'solid.sphere', 'appearance.assign', 'document.inspect']

def png(hexa, path, n=64):
    rgb = bytes.fromhex(hexa[1:]); raw = (b'\0' + rgb * n) * n
    part = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(raw)) + part(b'IEND', b''))
for h, n in SWATCHES: png(h, f'{OUT}/swatches/{n.lower()}.png')
for t in ('dark', 'light'): shutil.copy(f'{HERE}/themes/{t}.json', OUT)
shutil.copy(ICONS + 'panel.svg', f'{OUT}/icons/panel.svg')
for t in TOOLS: shutil.copy(ICONS + t[3] + '.svg', f'{OUT}/icons/{t[3]}.svg')

entries, buttons = [{'name': 'panel', 'effect': 'read', 'model_group': False, 'input_schema': {'type': 'object', 'title': 'Side Panel', 'x-solidcraft-icon': 'icons/panel.svg', 'x-solidcraft-dialog': False, 'properties': {}}}], {}
for group, name, label, icon, fields in TOOLS:
    need = [k for k, f in fields.items() if f.get('minItems')]
    schema = {'type': 'object', 'title': label, 'x-solidcraft-icon': f'icons/{icon}.svg', 'x-solidcraft-field-order': 'declared', 'properties': fields}
    if need: schema['required'] = need
    entries.append({'name': name, 'effect': 'edit', 'model_group': False, 'input_schema': schema})
    buttons.setdefault(group, []).append({'label': label, 'icon': f'icons/{icon}.svg', 'entry': name})
groups = list(buttons)
rows = []
for g in groups: rows += [{'widget': {'text': g}}] + [{'widget': {'toolbar': buttons[g][i:i + 2]}} for i in range(0, len(buttons[g]), 2)]
nodes = [{'widget': {'group': list(range(1, len(rows) + 1))}}, *rows]
manifest = {
    'id': 'smpl3d', 'name': 'Smpl3D', 'version': VERSION, 'description': 'A simpler workspace for people coming from direct modelling apps.',
    'updates': {'github': 'adham-almalla/smpl3d'},
    'capabilities': ['commands@0.2', 'ui@0.1', 'forms@0.1', 'themes@0.1'],
    'themes': [{'id': 'dark', 'source': 'dark.json'}, {'id': 'light', 'source': 'light.json'}],
    'runtime': {
        'module': 'smpl3d.wasm', 'commands': COMMANDS, 'entries': entries,
        'limits': {'fuel': 1000000000, 'memory_mib': 32, 'deadline_ms': 5000},
        'ui': {'ui_version': 1,
            'panels': [{'id': 'tools', 'title': 'Smpl3D', 'zones': ['right', 'left'], 'initially_visible': False, 'layout': {'root': 0, 'nodes': nodes}}],
            'workspaces': [{'id': 'smpl3d', 'name': 'Smpl3D', 'icon': 'ws_design', 'applies_to': ['part', 'assembly', 'sketch'],
                'ribbon': [{'name': 'Smpl3D', 'groups': [{'name': g, 'entries': [t[1] for t in TOOLS if t[0] == g] + (['panel'] if g == groups[-1] else [])} for g in groups]}],
                'panels': [['right', ['tools']]], 'builtin_panels': ['browser', 'history', 'assistant'], 'on_enter': None, 'on_exit': None}]}}}
json.dump(manifest, open(OUT + '/plugin.json', 'w'), indent=1)

print(len(TOOLS), 'tools')
