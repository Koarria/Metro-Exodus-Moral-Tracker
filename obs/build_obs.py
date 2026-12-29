"""Reproducible x64 Windows build, used by GitHub Actions."""
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
NAME='Metro_Exodus_OBS'
def run(*args,timeout=600):
    subprocess.run([str(x) for x in args],cwd=ROOT,check=True,timeout=timeout)
def main():
    if sys.platform!='win32' or struct.calcsize('P')!=8:
        raise RuntimeError('Build requires Windows x64.')
    out=ROOT/'dist'
    work=ROOT/'_build'
    shutil.rmtree(out,ignore_errors=True)
    shutil.rmtree(work,ignore_errors=True)
    out.mkdir()
    work.mkdir()
    args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--noupx',
          '--name',NAME,'--distpath',out,'--workpath',work/'work','--specpath',work]
    for f in ('obs.html','obs.css','obs.js'):
        args.extend(('--add-data',f'{ROOT/f}:.'))
    base=Path(sys.base_prefix)
    for p,dest in [(base/'LICENSE.txt','licenses/python'),(base/'tcl'/'tk8.6'/'license.terms','licenses/tk'),
                   (base/'tcl'/'tcl8.6'/'license.terms','licenses/tcl')]:
        if p.is_file():args.extend(('--add-data',f'{p}:{dest}'))
    run(*args,ROOT/'obs_app.py')
    exe=out/(NAME+'.exe')
    data=exe.read_bytes()
    pe=struct.unpack_from('<I',data,0x3c)[0]
    assert data[:2]==b'MZ' and data[pe:pe+4]==b'PE\x00\x00' and struct.unpack_from('<H',data,pe+4)[0]==0x8664
    run(exe,'--self-test',timeout=90)
    shutil.copyfile(ROOT/'README.md',out/'README.md')
    (out/'SHA256SUMS.txt').write_text(f'{hashlib.sha256(data).hexdigest()}  {exe.name}\n',encoding='ascii')
    (out/'BUILD_INFO.txt').write_text(f'Version: O01 test\nPython: {sys.version}\nPyInstaller: 6.22.3\nCommit: {os.environ.get("GITHUB_SHA","local")}\n',encoding='utf-8')
    print('Windows x64 EXE: build and frozen application self-test passed.')
if __name__=='__main__':main()
