# Portable decision runtime. Never write into the shared FLM installation or store.
$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot '.local\next-decision'
$folder = Join-Path $root 'models\D1-Omni-600M-NPU2'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
function Get-ImperioDecisionAsset($url, $path, $hash) {
    if (!(Test-Path -LiteralPath $path)) {
        curl.exe --retry 2 -fsSL $url -o "$path.partial"
        if ($LASTEXITCODE) {throw "Download failed for $path"}
        if ($hash -and (Get-FileHash -LiteralPath "$path.partial").Hash -ne $hash) {throw "Checksum mismatch for $path"}
        Move-Item -LiteralPath "$path.partial" -Destination $path
    }
    if ($hash -and (Get-FileHash -LiteralPath $path).Hash -ne $hash) {throw "Checksum mismatch for $path"}
}
$zip = Join-Path $root 'fastflowlm.zip'
Get-ImperioDecisionAsset 'https://github.com/ROCm/FastFlowLM/releases/download/v1.0.17/fastflowlm_1.0.17_windows_amd64.zip' $zip '1cfa27b8663189ec5f3e51fef097b007dc8401fed9a3e6db4c1a86eb9b6f7ec5'
if (!(Test-Path -LiteralPath "$root\bin")) {Expand-Archive -LiteralPath $zip -DestinationPath "$root\bin"}
$revision = 'f5aebee712952995fdbcd6d9591b37ded5083012'
foreach ($name in 'LICENSE','config.json','tokenizer.json','tokenizer_config.json','model.safetensors') {
    $sha = if ($name -eq 'model.safetensors') {'ddd17a4d5d80e47febb73902453bf4e1f76a5dd999cde54857ebde4f26025540'} else {''}
    Get-ImperioDecisionAsset "https://huggingface.co/FastFlowLM/D1-Omni-600M-NPU2/resolve/$revision/$name" "$folder\$name" $sha
}
Write-Output 'Verified portable FLM archive and decision weights.'
