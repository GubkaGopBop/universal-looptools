"""Build the installable extension using the version from its manifest."""
import argparse
from pathlib import Path
import tomllib
from zipfile import ZipFile, ZIP_DEFLATED
root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
version = tomllib.loads((root/'blender_manifest.toml').read_text())['version']
args.output.mkdir(parents=True, exist_ok=True)
target = args.output/f'universal_looptools-{version}.zip'
files = [root/n for n in ('__init__.py','curve_engine.py','sidebar.py','translations.py','blender_manifest.toml','LICENSE.txt','CREDITS.md','README.md','README_EN.md','README_RU.md','CHANGELOG.md')]
for folder in ('mesh_engine','lattice_engine'):
    files.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and (p.suffix in ('.py','.txt','.md') and not p.name.startswith('test_')))
with ZipFile(target,'w',ZIP_DEFLATED) as archive:
    for file in sorted(files): archive.write(file,file.relative_to(root).as_posix())
with ZipFile(target) as archive:
    assert archive.testzip() is None
    assert '__init__.py' in archive.namelist() and 'blender_manifest.toml' in archive.namelist()
print(target)
