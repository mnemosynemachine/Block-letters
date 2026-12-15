"""Assemble a local preview of the Basilica board from the shared lab page, without editing it.

    python tools/preview.py <out_dir>      then serve <out_dir> and open index.html#exp-basilica

Copies lab/jade-001/web/{index.html,app.js}, adds a 'basilica' entry to EXPS/THEMES (title, legend, demo
words) and links web/assets as assets-basilica. The same snippet (THEMES_ENTRY / CSS) is what the main lab
thread pastes into the shared page when it integrates the board.
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..'); WEB = os.path.join(K, '..', '..', 'jade-001', 'web')
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
THEMES_ENTRY = """  basilica: {title: 'Tile &amp; Error · Basilica', legend: [['#6b1830', 'Porphyry square, gilt quatrefoil: triple word'], ['#1f3a8a', 'Lapis square, gilt cross: double word'],
    ['#5f8a55', 'Verde antico square, gilt trefoil: triple letter'], ['linear-gradient(135deg,#a8741f,#f1c766,#a8741f)', 'Gold mosaic square: double letter'], ['#1f3a8a', 'Lapis square, gilt rosette (H8): start, double word']]},
"""
CSS = """html[data-exp="basilica"] main{grid-template-columns:auto!important}
html[data-exp="basilica"] #rackwrap{margin-top:-14px}
html[data-exp="basilica"] .cell{border-radius:0}
"""
app = open(os.path.join(WEB, 'app.js')).read()
app = app.replace("'murano'];", "'murano', 'basilica'];", 1)
app = app.replace("const THEMES = {\n", "const THEMES = {\n" + THEMES_ENTRY, 1)
assert 'basilica' in app, 'shared app.js changed: update preview.py'
open(os.path.join(OUT, 'app.js'), 'w').write(app)
html = open(os.path.join(WEB, 'index.html')).read().replace('.stagewrap{will-change:transform}', CSS + '.stagewrap{will-change:transform}', 1)
open(os.path.join(OUT, 'index.html'), 'w').write(html)
dst = os.path.join(OUT, 'assets-basilica')
if os.path.islink(dst) or os.path.exists(dst):
    shutil.rmtree(dst) if not os.path.islink(dst) else os.remove(dst)
shutil.copytree(os.path.join(K, 'web', 'assets'), dst)
print('preview ->', OUT)
