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
# Preserve the packaged bytes when Git autocrlf expands the source on checkout.
$notice = [IO.File]::ReadAllText("$PSScriptRoot\NOTICE.txt").Replace("`r`n", "`n")
[IO.File]::WriteAllText("$licenses\NOTICE.txt", $notice, [Text.Encoding]::ASCII)
Confirm-EngineFile "$licenses\NOTICE.txt" 'aa1edb333ca1c2e91842d480045fc8960cff9a719103e665462428bd08556d0b'
Get-EngineFile "$raw/LICENSE" "$licenses\llama-LICENSE.txt" '94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d'
Get-EngineFile "$raw/licenses/LICENSE-jsonhpp" "$licenses\llama-LICENSE-jsonhpp.txt" 'c0d068392ea65358b798b8c165103560f06e9e3b38c4ab4e2d8810a7b931af86'
Get-EngineFile "$raw/licenses/LICENSE-shaderc" "$licenses\llama-LICENSE-shaderc.txt" '41441f1c0fbb0da00f21c706a4a7ef1bc1e83327161520d59f7ae75eaef3b256'
Get-EngineFile "https://www.apache.org/licenses/LICENSE-2.0.txt" "$licenses\Gemma-Apache-2.0.txt" 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'

$base = 'gemma-4-E4B_q4_0-it'
if (-not (Get-ChildItem -LiteralPath $models -File -Filter '*.gguf')) {
    $digest = '676c35070db6dbe52f93e9c864ee0fba4eddea94b9c875d9cb10daff453fbaee'
    if ($SourceModel) {
        Confirm-EngineFile $SourceModel $digest
    } else {
        $SourceModel = Join-Path $lab "$base.gguf"
        $url = "$hub/google/gemma-4-E4B-it-qat-q4_0-gguf/resolve/4b4a2c1d584be7264f87aac328a1bc739ce81b6c"
        Get-EngineFile "$url/$base.gguf" $SourceModel $digest
    }
    & "$tools\llama-gguf-split.exe" --split-max-size 1500M $SourceModel (Join-Path $models $base)
    if ($LASTEXITCODE) {throw 'GGUF split failed'}
}
Confirm-EngineFile "$models\$base-00001-of-00004.gguf" 'd4e10ee0a4373451e4f25ec0e52a7e58e9450fc062cabf320bc4f11e4f79ca5d'
Confirm-EngineFile "$models\$base-00002-of-00004.gguf" 'cda9fbd36b950cc4bdbd10f0d99828da217125b0a5ea5800d0eb833f786eb7ea'
Confirm-EngineFile "$models\$base-00003-of-00004.gguf" 'ccfc7483eadb57d698b2a7f0dbb3f0e07fc3cb49638a8c50af2bb0b5d37f2043'
Confirm-EngineFile "$models\$base-00004-of-00004.gguf" '778e8da0b8827092c2cf8b401a4891e7bd1995a3cafd386046d320214655b24d'
Write-Output 'Local engine payload ready'
