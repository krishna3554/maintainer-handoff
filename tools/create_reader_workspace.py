"""Create a blinded, separate reader workspace (run only on cloud).

An honest baseline requires no approved record or answer key in the reader folder.
This is experiment isolation, not a hardened OS security boundary.
"""
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2: raise SystemExit('Usage: python tools/create_reader_workspace.py NEW_DIRECTORY')
target=Path(sys.argv[1]).resolve()
if target.exists(): raise SystemExit('Destination already exists; choose a new reader workspace')
if target.is_relative_to(ROOT): raise SystemExit('Choose a separate directory outside the writer project')
target.mkdir(parents=True)
for name in ('handoff','demo_repo'):
    shutil.copytree(ROOT/name,target/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.git'))
(target/'fixtures').mkdir()
shutil.copy2(ROOT/'fixtures'/'tickets.json',target/'fixtures'/'tickets.json')
shutil.copy2(ROOT/'agents'/'reader.md',target/'AGENTS.md')
shutil.copy2(ROOT/'requirements.txt',target/'requirements.txt')
shutil.copy2(ROOT/'.gitignore',target/'.gitignore')
print(f'Created blinded reader workspace: {target}')
