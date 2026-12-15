"""Package the Duet game export: frame, rack, ledge PNGs + one registration.json.
Usage: python package_duet.py /tmp/duet lab/jade-005/duet-export"""
import json, os, shutil, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
b = json.load(open(os.path.join(src, 'duet_board_tilt.json')))
r = json.load(open(os.path.join(src, 'duet_rack_tilt.json')))
reg = {'theme': 'mesoamerican-jade', 'source_commit': 'see git log of this folder', 'px_per_square': 128,
       'camera': 'orthographic, straight down (0 deg elevation), same camera for board and rack, key light from the upper left',
       'board_frame': {'file': 'board-frame.png', **{k: v for k, v in b['duet'].items() if k != 'camera'},
                       'grid_intrusions': b.get('grid_intrusions'),
                       'note': 'Playing area is plain honed jade; no frame, corner or relief pixel lies inside the grid rectangle.'},
       'rack': {'file': 'rack.png', 'ledge_file': 'rack-ledge.png', **{k: v for k, v in r['duet_rack'].items() if k != 'camera'},
                'note': 'Draw tiles between rack.png (behind) and rack-ledge.png (in front). Slots are [x, y, w, h] in rack pixels.'}}
for f in ('board-frame.png', 'rack.png', 'rack-ledge.png'):
    im = Image.open(os.path.join(src, f)); assert im.mode == 'RGBA', f
    im.save(os.path.join(dst, f), optimize=True)
    print(f, im.size, os.path.getsize(os.path.join(dst, f)) // 1024, 'KB')
json.dump(reg, open(os.path.join(dst, 'registration.json'), 'w'), indent=1)
print(json.dumps(reg['board_frame']['grid']))
