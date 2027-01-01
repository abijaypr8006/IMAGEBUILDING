# Optional. Invoke with -Remove to undo. A shortcut starts only this app, for the current user.
param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$startup = [Environment]::GetFolderPath('Startup')
$target = Join-Path $startup 'BOOBS Prompt Studio.lnk'
$agent = Join-Path $PSScriptRoot 'agent.py'
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($target)
if ((Test-Path -LiteralPath $target) -and ($link.Arguments -ne ('"' + $agent + '" --background'))) {
    throw 'Another shortcut already uses this name.'
}
if ($Remove) {
    if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target }
    return
}
if (!(Test-Path -LiteralPath (Join-Path $PSScriptRoot '.runtime\qwen.gguf'))) { throw 'Run Setup.cmd first.' }
$link.TargetPath = (Get-Command pythonw.exe).Source
$link.WorkingDirectory = $PSScriptRoot
$link.Arguments = '"' + $agent + '" --background'
$link.Description = 'BOOBS local prompt studio'
$link.Save()
Write-Output 'BOOBS will run in the background at sign-in. Use Ctrl+Alt+A to open it.'
