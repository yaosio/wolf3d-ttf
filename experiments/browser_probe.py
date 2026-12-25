from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation

def pr(asm):
    p=Program(); p.fromAssembly(asm); return p
ROOT=Path(__file__).parent.parent/'dist'/'probe'; ROOT.mkdir(exist_ok=True)
for n,prep,var,gasp in [('base',0,0,0),('prep',1,0,0),('var',0,1,0),('both',1,1,0),('gasp',1,1,1)]:
    p=TTGlyphPen(None);p.moveTo((0,0));p.lineTo((1000,0));p.lineTo((1000,300));p.lineTo((0,300));p.closePath()
    g=p.glyph()
    a=['SVTCA[0]','PUSHB[ ]','2','MPPEM[ ]','PUSHW[ ]','3200','MUL[ ]','SCFS[ ]','PUSHB[ ]','3','MPPEM[ ]','PUSHW[ ]','3200','MUL[ ]','SCFS[ ]']
    g.program=pr(a)
    fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(['.notdef','A']);fb.setupCharacterMap({65:'A'});fb.setupGlyf({'.notdef':TTGlyphPen(None).glyph(),'A':g})
    fb.setupHorizontalMetrics({'.notdef':(500,0),'A':(1000,0)});fb.setupHorizontalHeader(ascent=1000,descent=0)
    fb.setupNameTable({'familyName':'Probe '+n,'styleName':'Regular'});fb.setupOS2();fb.setupPost()
    if prep:
        t=newTable('prep');t.program=pr(['SVTCA[0]']);fb.font['prep']=t
    if var:
        fb.setupFvar(axes=[('TIME',0,0,1,'Time')],instances=[])
        fb.setupGvar({'A':[TupleVariation({'TIME':(0,1,1)},[(0,0)]*8)]})
    if gasp:
        t=newTable('gasp');t.gaspRange={65535:15};fb.font['gasp']=t
    fb.font['maxp'].maxStackElements=10;fb.font['maxp'].maxSizeOfInstructions=64
    fb.save(ROOT/(n+'.ttf'))
html='<!doctype html><meta charset=utf-8><title>Native hint probe</title><style>body{background:#111;color:#fa9;font-family:monospace}.sample{display:inline-block;margin-right:10px;vertical-align:bottom}'+''.join('@font-face{font-family:'+n+';src:url('+n+'.ttf)}' for n in ('base','prep','var','both','gasp'))+'</style><h2>Hinted rectangle is 78% tall; unhinted 30%.</h2>'
for n in ('base','prep','var','both','gasp'):
    html+=f'<div>{n} '
    for size in (24,48,96,160):
        html+=f'<span class=sample style="font-family:{n};font-size:{size}px;line-height:1;font-variation-settings:\'TIME\' .5;text-rendering:optimizeSpeed">A</span>'
    html+='</div>'
(ROOT/'index.html').write_text(html)
