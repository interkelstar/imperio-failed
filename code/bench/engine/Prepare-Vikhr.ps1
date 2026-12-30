# Local development only. No account, remote code or model installation.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$lab = Join-Path $root '.local\engine-lab'
$file = 'QVikhr-3-4B-Instruction-Q4_K_M.gguf'
$revision = 'ab5a2e9090cd1643ea48f3eb86d7b8fde8df8db6'
$hash = '9d131e93d5c4841346a6965610daebb698218a1cec83c36f6b1d4829c25d6425'
$uri = "https://huggingface.co/Vikhrmodels/QVikhr-3-4B-Instruction-GGUF/resolve/$revision/$file"
$path = Join-Path $lab $file
function Confirm-VikhrWeights([string]$Artifact) {
    $entry = Get-Item -LiteralPath $Artifact
    if (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $entry.Length -ne 2497281088 -or (Get-FileHash -LiteralPath $Artifact).Hash -ne $hash) {
        throw 'Model differs from the published LFS entry'
    }
}
if (-not (Test-Path -LiteralPath $path)) {
    $stage = Join-Path $lab ('vikhr-' + [guid]::NewGuid().ToString('N') + '.partial')
    & curl.exe -q -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 30 --max-time 1200 --retry 2 -o $stage $uri
    if ($LASTEXITCODE) {throw 'Failed to fetch development weights'}
    Confirm-VikhrWeights $stage
    [IO.File]::Move($stage,$path)
}
Confirm-VikhrWeights $path
Write-Output "Verified $file $hash"
