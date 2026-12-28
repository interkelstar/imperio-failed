# Developer-only preparation of the installer payload. No downloads run in the app.
param([string]$SourceModel = '')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$lab = Join-Path $root '.local\engine-lab'
$out = Join-Path $root '.local\desk-engine'
$runtime = Join-Path $out 'runtime'
$licenses = Join-Path $out 'LICENSES'
$models = Join-Path $out 'models'
New-Item -ItemType Directory -Force $lab,$runtime,$licenses,$models | Out-Null

function Confirm-EngineFile([string]$Path, [string]$Digest) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Digest) {
        throw "Unexpected SHA-256 for $Path"
    }
}

function Get-EngineFile([string]$Url, [string]$Path, [string]$Digest) {
    if (-not (Test-Path -LiteralPath $Path)) {
        & curl.exe -fLsS --retry 2 -o "$Path.partial" $Url
        if ($LASTEXITCODE) {throw "Download failed for $Path"}
        Confirm-EngineFile "$Path.partial" $Digest
        Move-Item -LiteralPath "$Path.partial" -Destination $Path
    }
    Confirm-EngineFile $Path $Digest
}

$release = 'https://github.com/ggml-org/llama.cpp/releases/download/b13368'
$raw = 'https://raw.githubusercontent.com/ggml-org/llama.cpp/b13368'
$hub = 'https://huggingface.co'
$archive = Join-Path $lab 'b13368.zip'
Get-EngineFile "$release/llama-b13368-bin-win-vulkan-x64.zip" $archive '77549767d85ad0fa04d8c5823394baad7b24ee032e2f444b065c65d51e125a07'
$tools = Join-Path $lab ('build-'+[guid]::NewGuid().ToString('N'))
Expand-Archive -LiteralPath $archive -DestinationPath $tools
foreach ($file in ('ggml.dll','ggml-base.dll','ggml-cpu-*.dll','ggml-vulkan.dll','llama-server-impl.dll',
                   'llama-server.exe','libomp.dll','llama.dll','llama-common.dll','mtmd.dll')) {
    foreach ($asset in (Get-ChildItem -File -Path (Join-Path $tools $file))) {
        $path = Join-Path $runtime $asset.Name
        if (-not (Test-Path -LiteralPath $path)) { Copy-Item -LiteralPath $asset.FullName -Destination $path }
        Confirm-EngineFile $path (Get-FileHash -LiteralPath $asset.FullName).Hash
    }
}
Copy-Item -LiteralPath "$tools\LICENSE-LLVM-OpenMP" -Destination "$licenses\LLVM-OpenMP.txt"
Copy-Item -LiteralPath "$PSScriptRoot\NOTICE.txt" -Destination $licenses
Get-EngineFile "$raw/LICENSE" "$licenses\llama-LICENSE.txt" '94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d'
Get-EngineFile "$raw/licenses/LICENSE-jsonhpp" "$licenses\llama-LICENSE-jsonhpp.txt" 'c0d068392ea65358b798b8c165103560f06e9e3b38c4ab4e2d8810a7b931af86'
Get-EngineFile "$raw/licenses/LICENSE-shaderc" "$licenses\llama-LICENSE-shaderc.txt" '41441f1c0fbb0da00f21c706a4a7ef1bc1e83327161520d59f7ae75eaef3b256'
Get-EngineFile "$hub/Qwen/Qwen3-4B-Instruct-2507/resolve/cdbee75f17c01a7cc42f958dc650907174af0554/LICENSE" "$licenses\Qwen-Apache-2.0.txt" '832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e'

$base = 'Qwen3-4B-Instruct-2507-Q4_K_M'
$first = Join-Path $models "$base-00001-of-00002.gguf"
$second = Join-Path $models "$base-00002-of-00002.gguf"
if (-not (Test-Path -LiteralPath $first) -and -not (Test-Path -LiteralPath $second)) {
    $digest = '8cdb57cbb880d313736a9bc4e3d3d2485f145b5e19cf33783746e753e82641fc'
    if ($SourceModel) {
        Confirm-EngineFile $SourceModel $digest
    } else {
        $SourceModel = Join-Path $lab "$base.gguf"
        $url = "$hub/lmstudio-community/Qwen3-4B-Instruct-2507-GGUF/resolve/4edb920b6f14e3b9284d4502a6485103d72cde05"
        Get-EngineFile "$url/$base.gguf" $SourceModel $digest
    }
    & "$tools\llama-gguf-split.exe" --split-max-size 1500M $SourceModel (Join-Path $models $base)
    if ($LASTEXITCODE) {throw 'GGUF split failed'}
}
Confirm-EngineFile $first '323020f7ffa560341cdf3eab3b5e77527090c819d02154377a48af76274fa74f'
Confirm-EngineFile $second '6cc07f546eaaf0369124594eb75e82093f991f056620e18c16f317df7da38c7b'
Write-Output 'Local engine payload ready'
