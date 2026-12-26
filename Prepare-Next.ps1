# Add only the isolated streaming backend to a configured Alpha checkout.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $base = '.local\next-giga'
    foreach ($path in '.local\py\python.exe', '.local\small\model.bin', '.local\lab\torch', '.local\lab\transformers') {
        if (!(Test-Path -LiteralPath $path)) { throw "Missing prerequisite $path. See docs/next.md." }
    }
    $origin = 'https://huggingface.co/ai-sage/GigaAM-v4/resolve/180301a192bb45bc2b2ca122e0d4aab24ffe7a96'
    $files = @{
        'config.json' = '05BC09964EE47E29C1E926EF01D70978E3D686D102F1CA0324067BEAD88682CA'
        'modeling_gigaam.py' = 'DC0B2B56E98C55DDDCCE2EC6400EA8DF3958883A700C153A869577BCF4F52DB8'
        'raw_tokenizer.model' = 'DCBE2598D1B374065091832970593A06065D498A43FBB1787DE73E180D0556BC'
        'e2e_tokenizer.model' = 'F547BCB38E071694EF1DDB25D9D40C86B4AB88CD0B16AB9FD52F27DD52C48E39'
        'model.safetensors' = '2C38690C38EDBD9DFC2190F1A2DACDCFBEA2A692078457FC145A6034C031840A'
    }
    New-Item -ItemType Directory -Force -Path $base | Out-Null
    foreach ($name in $files.Keys) {
        $path = Join-Path $base $name
        if (!(Test-Path -LiteralPath $path)) {
            Invoke-WebRequest -UseBasicParsing -Uri "$origin/$name" -OutFile "$path.partial"
            if ((Get-FileHash -LiteralPath "$path.partial").Hash -ne $files[$name]) { throw "Invalid $name" }
            Move-Item -LiteralPath "$path.partial" -Destination $path
        }
        if ((Get-FileHash -LiteralPath $path).Hash -ne $files[$name]) { throw "Unexpected local $name" }
    }
    if (!(Test-Path -LiteralPath "$base\packages")) {
        .local\py\python.exe -m pip --isolated install --disable-pip-version-check --target "$base\packages" --no-deps omegaconf==2.3.0 antlr4-python3-runtime==4.9.3 soundfile==0.14.0 torchaudio==2.11.1
        if ($LASTEXITCODE) { throw 'Failed to prepare the isolated speech worker' }
    }
    Write-Output 'Local assets verified. See docs/next.md for the synthetic checks.'
} finally {
    Pop-Location
}
