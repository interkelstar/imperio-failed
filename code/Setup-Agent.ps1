param([switch]$Lab,[switch]$FollowUpSpeech)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    $py='.local/py/python.exe'
    if (!(Test-Path $py)) { throw 'Run Setup.ps1 first' }
    $pth='.local/py/python312._pth'
    foreach ($path in '..\aux','Pythonwin') {
        if ((Get-Content $pth) -notcontains $path) { Add-Content -Encoding ascii $pth $path }
    }
    function Get-ImperioWeights($repo,$revision,$directory,$names) {
        $dest=".local/$directory"
        New-Item -ItemType Directory -Force $dest | Out-Null
        $list=Invoke-RestMethod "https://huggingface.co/api/models/$repo/revision/$revision`?blobs=true"
        foreach ($entry in $list.siblings) {
            $name=$entry.rfilename
            if ($name -notmatch $names) {continue}
            $file="$dest/$name"
            New-Item -ItemType Directory -Force (Split-Path -Parent $file) | Out-Null
            if (!(Test-Path $file) -or (Get-Item $file).Length -ne $entry.size) {
                curl.exe --retry 2 -fsSL "https://huggingface.co/$repo/resolve/$revision/$name" -o $file
                if ($LASTEXITCODE) {throw "Download failed for $name"}
            }
            if ($entry.lfs.sha256 -and (Get-FileHash $file).Hash -ne $entry.lfs.sha256) {throw "Invalid weights $name"}
        }
    }
    $wheels=@('comtypes==1.5.0','pillow==13.0.0','psutil==7.2.2','faster-whisper==1.2.1','ctranslate2==4.9.3','av==19.1.0','tokenizers==0.22.2','huggingface-hub==2.8.0','tqdm','pyyaml','filelock','fsspec','typing_extensions','httpx','httpcore','certifi','h11','anyio','idna','colorama','numpy==2.5.5','onnxruntime==1.32.0','flatbuffers','protobuf','packaging')
    $wheels+='sentencepiece==0.2.3'
    if ($FollowUpSpeech) {
        $wheels+=@('pymorphy3==2.0.6','dawg2-python==0.9.0','pymorphy3-dicts-ru==2.4.417150.4580142','setuptools==84.2.1')
    }
    & $py -m pip --isolated install --disable-pip-version-check --target .local/aux --upgrade --only-binary=:all: --no-deps @wheels
    if ($LASTEXITCODE) {throw 'Failed to install agent dependencies'}
    $pack='.local/ru_en.zip'
    $digest='E9BA8BF722D10A4A4C39F74289D5938FD47EAC08DBE4ED0AFD22D89445A5C3AC'
    if (!(Test-Path $pack) -or (Get-FileHash $pack).Hash -ne $digest) {
        curl.exe --retry 2 -fsSL 'https://argos-net.com/v1/translate-ru_en-1_9.argosmodel' -o $pack
        if ($LASTEXITCODE -or (Get-FileHash $pack).Hash -ne $digest) {throw 'Invalid Argos translation package'}
    }
    tar.exe -xf $pack -C .local translate-ru_en-1_9/model translate-ru_en-1_9/sentencepiece.model
    if ($LASTEXITCODE) {throw 'Failed to extract translation model'}
    Get-ImperioWeights 'Systran/faster-whisper-base' ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66 asr '^(config.json|model.bin|tokenizer.json|vocabulary.txt)$'
    Get-ImperioWeights 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2' e8f8c211226b894fcb81acc59f3b34ba3efd5f42 labels '^(tokenizer\.json|onnx/model_quint8_avx2\.onnx)$'
    if ($FollowUpSpeech) {
        Get-ImperioWeights 'Systran/faster-whisper-small' 536b0662742c02347bc0e980a01041f333bce120 small '^(config.json|model.bin|tokenizer.json|vocabulary.txt)$'
    }
    if ($Lab) {
        & $py -m pip --isolated install --disable-pip-version-check --target .local/lab --upgrade --only-binary=:all: torch==2.16.0 torchvision==0.29.2 transformers==5.5.0 onnxruntime-genai==0.20.0
        if ($LASTEXITCODE) {throw 'Vision lab installation failed'}
        $pattern='^[^/]+\.(json|safetensors|jinja|onnx|data)$'
        Get-ImperioWeights 'eschatialabs/Deixis-0.8B' a700e9e219f3073061b338a54bedbbcb7894bba1 deixis $pattern
        Get-ImperioWeights 'microsoft/Sico-GUI-4B' 957a5a826427f933853282d9ae7a0bfe83120ada microsoft $pattern
        Get-ImperioWeights 'amd/Qwen3-VL-4B-Instruct_rai_1.9.0_npu' 2b114c04c532e4c2798c61459b41edb0c2fdffb2 amd $pattern
    }
    & $py -c "import perception,local_ai,faster_whisper;print('Agent imports OK')"
    if ($LASTEXITCODE) {throw 'Import check failed'}
    if (!(Test-Path "$HOME\.cache\lemonade\bin\flm\npu\flm.exe")) { Write-Warning 'FastFlowLM required for agent mode' }
} finally { Pop-Location }
