"""Windows app window and global keyboard shortcut. No startup registration."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import subprocess
import webbrowser

PORT = 18467
URL = f'http://127.0.0.1:{PORT}'
hotkey = ''


def show():
    if os.name=='nt':
        u=ctypes.windll.user32
        u.FindWindowW.restype=wintypes.HWND
        handle=u.FindWindowW('Chrome_WidgetWin_1','BOOBS · Prompt studio')
        if handle:
            u.ShowWindow(wintypes.HWND(handle),9)
            u.SetForegroundWindow(wintypes.HWND(handle))
            return
        for folder in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'):
            for path in ('Microsoft/Edge/Application/msedge.exe','Google/Chrome/Application/chrome.exe'):
                browser=Path(os.environ.get(folder,''))/path
                if browser.is_absolute() and browser.is_file():
                    subprocess.Popen([str(browser),'--app='+URL,'--no-first-run'])
                    return
    webbrowser.open(URL)


def listen():
    global hotkey
    if os.name!='nt':
        return
    u=ctypes.windll.user32
    for flags, label in [(3,'Ctrl + Alt + A'),(7,'Ctrl + Alt + Shift + A')]:
        if u.RegisterHotKey(None,1,flags|0x4000,ord('A')):
            hotkey=label
            break
    if not hotkey:
        return
    msg=wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg),None,0,0)>0:
        if msg.message==0x312:
            show()
