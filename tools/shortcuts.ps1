# Makes "Ni Zhan" on the desktop and in the Start menu start the game through play.bat, which gets new translations
# first. Replaces the separate "Ni Zhan English" shortcut. play.bat runs this once.
$tr = Split-Path $PSScriptRoot
$game = Split-Path (Split-Path $tr)
$desktop = if ($env:NZ_DESKTOP) { $env:NZ_DESKTOP } else { [Environment]::GetFolderPath('Desktop') }
$start = if ($env:NZ_STARTMENU) { $env:NZ_STARTMENU } else { [Environment]::GetFolderPath('Programs') }
try {
    foreach ($place in $desktop, $start) {
        $link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $place 'Ni Zhan.lnk'))
        $link.TargetPath = Join-Path $tr 'play.bat'
        $link.WorkingDirectory = $tr
        $link.IconLocation = "$(Join-Path $game 'TCLS\Client.exe'),0"
        $link.Save()
        Remove-Item -LiteralPath (Join-Path $place 'Ni Zhan English.lnk') -Force -ErrorAction SilentlyContinue
    }
    Set-Content -LiteralPath (Join-Path (Split-Path $tr) 'shortcuts-2.txt') -Value 'done'
    Write-Host 'The game now has one shortcut, "Ni Zhan", on the desktop and in the Start menu.'
}
catch { Write-Host "Could not make the shortcuts: $($_.Exception.Message)" }
