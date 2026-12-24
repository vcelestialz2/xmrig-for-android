from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SOURCES = ('__main__.py', 'app/src/main/python/minero.py', 'app/src/main/assets/index.html')
PROJECT = (*SOURCES, '.github/workflows/android.yml', '.gitignore', 'README.md',
           'app/build.gradle', 'app/src/main/AndroidManifest.xml',
           'app/src/main/java/ar/lumbre/MainActivity.java', 'settings.gradle',
           'android-build.sh', 'native.sh', 'termux.sh', 'package.py', 'test_lumbre.py', 'test_panel.js', 'Lumbre.pyz')


def build(name, files, destination):
    with ZipFile(ROOT / name, 'w') as archive:
        for source in sorted(files):
            info = ZipInfo(destination(source))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (ROOT / source).read_bytes(), ZIP_DEFLATED)


if __name__ == '__main__':
    build('Lumbre.pyz', SOURCES, lambda path: Path(path).name)
    build('Lumbre.zip', PROJECT, lambda path: 'Lumbre/' + path)
