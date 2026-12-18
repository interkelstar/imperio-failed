# Create a local launcher, without pinning it or changing startup settings.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $target = (Resolve-Path '.local\py\pythonw.exe').Path
    & .\.local\py\python.exe -c "import sys; sys.path.insert(0,'src'); from imperio import QApplication,icon; app=QApplication([]); assert icon().pixmap(64,64).save('.local/imperio.ico','ICO')"
    if ($LASTEXITCODE) { throw 'Could not render the launcher icon.' }
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $PSScriptRoot 'Imperio.lnk'))
    $link.WorkingDirectory = $PSScriptRoot
    $link.TargetPath = $target
    $link.Arguments = '-X utf8 src\imperio.py'
    $link.IconLocation = (Resolve-Path '.local\imperio.ico').Path
    $link.Save()
} finally {
    Pop-Location
}
