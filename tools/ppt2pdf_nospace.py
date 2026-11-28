"""PPTX -> PDF (LibreOffice) with Asian/non-Asian auto spacing turned OFF on every paragraph.
usage: python3 ppt2pdf_nospace.py in.pptx out.pdf"""
import sys, os, time, subprocess, uno
from com.sun.star.beans import PropertyValue
def pv(n, v): p = PropertyValue(); p.Name = n; p.Value = v; return p
src, dst = map(os.path.abspath, sys.argv[1:3])
port = 2002 + os.getpid() % 1000
prof = '/tmp/lo_prof_%d' % os.getpid()
proc = subprocess.Popen(['soffice', '--headless', '--invisible', '--norestore', '-env:UserInstallation=file://' + prof,
                         '--accept=socket,host=127.0.0.1,port=%d;urp;' % port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ctx = None
for _ in range(60):
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
        ctx = resolver.resolve('uno:socket,host=127.0.0.1,port=%d;urp;StarOffice.ComponentContext' % port); break
    except Exception: time.sleep(1)
desktop = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(src), '_blank', 0, (pv('Hidden', True),))
count = 0
def fix_text(t):
    global count
    try: e = t.createEnumeration()
    except Exception: return
    while e.hasMoreElements():
        para = e.nextElement()
        try:
            if para.getPropertySetInfo().hasPropertyByName('ParaIsCharacterDistance'):
                para.ParaIsCharacterDistance = False; count += 1
        except Exception: pass
def walk(shape):
    if shape.ShapeType.endswith('GroupShape'):
        for i in range(shape.getCount()):
            walk(shape.getByIndex(i))
        return
    if shape.ShapeType.endswith('TableShape'):
        model = shape.Model
        for r in range(model.Rows.Count):
            for c in range(model.Columns.Count):
                cell = model.getCellByPosition(c, r)
                try: cell.ParaIsCharacterDistance = False
                except Exception: pass
                fix_text(cell.Text)
        return
    try: fix_text(shape.Text)
    except Exception: pass
for pages in (doc.DrawPages, doc.MasterPages):
    for i in range(pages.Count):
        pg = pages.getByIndex(i)
        for j in range(pg.Count): walk(pg.getByIndex(j))
doc.storeToURL(uno.systemPathToFileUrl(dst), (pv('FilterName', 'impress_pdf_Export'),))
doc.close(True)
try: desktop.terminate()
except Exception: pass
proc.wait(timeout=30)
print('paragraphs fixed:', count, '->', dst)
