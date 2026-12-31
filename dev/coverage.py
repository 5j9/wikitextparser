from os import chdir
from pathlib import Path
from subprocess import run
from webbrowser import open_new_tab

repo = Path(__file__).parent.parent
chdir(repo)
uv_run = ['uv', 'run', '--with', 'coverage']
run([*uv_run, 'coverage', 'run', '-m', 'pytest'])
run([*uv_run, 'coverage', 'html'])
open_new_tab(f'{repo}/htmlcov/index.html')
