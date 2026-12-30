# Download only versioned data files. No third-party Python code is imported.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $base = '.local\next-e5'
    $origin = 'https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3'
    $files = @{
        'tokenizer.json' = '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'
        'onnx/model.onnx' = 'ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665'
    }
    New-Item -ItemType Directory -Force -Path $base | Out-Null
    foreach ($name in $files.Keys) {
        $path = Join-Path $base (Split-Path -Leaf $name)
        if (!(Test-Path -LiteralPath $path)) {
            curl.exe --retry 2 -fsSL "$origin/$name" -o "$path.partial"
            if ($LASTEXITCODE -or (Get-FileHash -LiteralPath "$path.partial").Hash -ne $files[$name]) {
                throw "Invalid download for $name"
            }
            Move-Item -LiteralPath "$path.partial" -Destination $path
        }
        if ((Get-FileHash -LiteralPath $path).Hash -ne $files[$name]) { throw "Unexpected local $name" }
    }
    Write-Output 'Local relevance model verified.'
} finally {
    Pop-Location
}
