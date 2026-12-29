"""Find exactly one supported Metro Exodus process; read-only."""
import csv
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import subprocess

GAME = 'MetroExodus.exe'
EXPECTED_SHA = '4cd2d25479ff0b574e89bcb0351f73028bf3a232762423a5a24a5b206170f572'
TEXT_LO, TEXT_HI = 0x1000, 0x104547c
RDATA_LO, RDATA_HI = 0x1046000, 0x1598d78

def pids():
    out = subprocess.check_output(['tasklist','/FI',f'IMAGENAME eq {GAME}','/FO','CSV','/NH'],
                                  text=True, errors='replace', creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return [int(row[1]) for row in csv.reader(out.splitlines())
            if len(row)>=2 and row[0].lower()==GAME.lower() and row[1].isdigit()]

def main_module(memory):
    psapi = C.WinDLL('psapi', use_last_error=True)
    enum = psapi.EnumProcessModulesEx
    enum.argtypes = [W.HANDLE,C.POINTER(W.HMODULE),W.DWORD,C.POINTER(W.DWORD),W.DWORD]
    enum.restype = W.BOOL
    modules = (W.HMODULE * 2048)()
    needed = W.DWORD()
    if not enum(memory.handle, modules, C.sizeof(modules), C.byref(needed), 3):
        raise C.WinError(C.get_last_error())
    if not C.sizeof(W.HMODULE) <= needed.value <= C.sizeof(modules):
        raise RuntimeError('Modulliste nicht vollständig.')
    get_name = psapi.GetModuleFileNameExW
    get_name.argtypes = [W.HANDLE,W.HMODULE,W.LPWSTR,W.DWORD]
    get_name.restype = W.DWORD
    name = C.create_unicode_buffer(32768)
    if not get_name(memory.handle,modules[0],name,len(name)):
        raise C.WinError(C.get_last_error())
    if Path(name.value).resolve() != memory.path.resolve():
        raise RuntimeError('Hauptmodul stimmt nicht mit der EXE überein.')
    return int(modules[0])
