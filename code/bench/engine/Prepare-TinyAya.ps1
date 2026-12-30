# Personal non-commercial research only. See tiny-aya.md. No account, remote code or model installation.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$lab = Join-Path $root '.local\engine-lab'
$file = 'tiny-aya-global-q4_k_m.gguf'
$revision = 'a602ea7eeec3a4ad6f77a1b8cf6a53512824922b'
$hash = 'd01d995272af305b2b843efcff8a10cf9869cf53e764cb72b0e91b777484570a'
$uri = "https://huggingface.co/CohereLabs/tiny-aya-global-GGUF/resolve/$revision/$file"
$path = Join-Path $lab $file
function Confirm-TinyAyaWeights([string]$Artifact) {
    $entry = Get-Item -LiteralPath $Artifact
    if (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $entry.Length -ne 2143977056 -or (Get-FileHash -LiteralPath $Artifact).Hash -ne $hash) {
        throw 'Model differs from the published LFS entry'
    }
}
if (-not (Test-Path -LiteralPath $path)) {
    if ((Get-PSDrive C).Free -lt 24GB) {throw 'Disk reserve'}
    $stage = Join-Path $lab ('aya-' + [guid]::NewGuid().ToString('N') + '.partial')
    & curl.exe -q -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 30 --max-time 1200 --retry 2 -o $stage $uri
    if ($LASTEXITCODE) {throw 'Failed to fetch development weights'}
    Confirm-TinyAyaWeights $stage
    [IO.File]::Move($stage,$path)
}
Confirm-TinyAyaWeights $path
Write-Output "Verified $file $hash"
