#!/usr/bin/env python3
"""Splice src/materials/{layer.css,engine.js,shader.glsl} into docs/index.html between the
materials markers. The app stays a single file with no build step at runtime;
this only keeps the material sources reviewable on their own."""
import pathlib,sys
root=pathlib.Path(__file__).resolve().parent.parent
page=root/'docs'/'index.html';s=page.read_text()
for name,open_,close in (('layer.css','/*<materials-css>*/','/*</materials-css>*/'),('engine.js','//<materials-js>','//</materials-js>')):
    src=(root/'src'/'materials'/name).read_text().rstrip()+'\n'
    if name=='engine.js':
        # The v2 shader lives in its own file; comments and indentation are dropped on the way in.
        glsl='\n'.join(l.split('//')[0].strip() for l in (root/'src'/'materials'/'shader.glsl').read_text().splitlines())
        glsl='\n'.join(l for l in glsl.splitlines() if l)
        assert '`' not in glsl and '${' not in glsl
        src=src.replace("/*#shader*/''",'`'+glsl+'`')
    a=s.index(open_)+len(open_);b=s.index(close)
    s=s[:a]+'\n'+src+s[b:]
if '--check' in sys.argv:
    sys.exit(0 if s==page.read_text() else 'docs/index.html is out of date: run tools/build-materials.py')
page.write_text(s)
