from pathlib import Path
import zipfile
with zipfile.ZipFile('Lumbre.pyz','w',zipfile.ZIP_DEFLATED) as z:
    for f in ('__main__.py','app/src/main/python/minero.py','app/src/main/assets/index.html'):
        z.write(f,Path(f).name)
# Include bytecode for this interpreter while retaining portable Python sources.
import py_compile, tempfile
with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile('Lumbre.pyz','a',zipfile.ZIP_DEFLATED) as z:
    for f in ('__main__.py','app/src/main/python/minero.py'):
        name = Path(f).name
        file = py_compile.compile(f,cfile=tmp+'/'+name+'c',dfile=name,doraise=True,
            invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        z.write(file,name+'c')
