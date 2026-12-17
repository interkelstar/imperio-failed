param([switch]$Tests)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    function Get-VerifiedFile($Url,$File,$Hash) {
        if (!(Test-Path -LiteralPath $File)) {
            curl.exe --retry 3 -fLsS $Url -o $File
            if ($LASTEXITCODE) { throw "Download failed: $File" }
        }
        if ((Get-FileHash -LiteralPath $File).Hash -ne $Hash) { throw "Hash mismatch: $File" }
    }
    function Expand-Local($File,$Folder) {
        New-Item -ItemType Directory -Force $Folder | Out-Null
        tar.exe -xf $File -C $Folder
        if ($LASTEXITCODE) { throw "Extraction failed: $File" }
    }
    New-Item -ItemType Directory -Force .local,bin | Out-Null
    Get-VerifiedFile https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip .local/py.zip 4ACBED6DD1C744B0376E3B1CF57CE906F9DC9E95E68824584C8099A63025A3C3
    Expand-Local .local/py.zip .local/py
    @('python312.zip','.','..\..\src','win32','win32\lib','pywin32_system32','..\aux','Pythonwin') | Set-Content -Encoding ascii .local/py/python312._pth
    if (!(Test-Path .local/pip.zip)) {
        $p = Invoke-RestMethod https://pypi.org/pypi/pip/25.1.1/json
        $url = ($p.urls | Where-Object filename -like '*.whl').url
    }
    Get-VerifiedFile $url .local/pip.zip 2913A38A2ABF4EA6B64AB507BD9E967F3B53DC1EDE74B01B0931E1CE548751AF
    Expand-Local .local/pip.zip .local/py
    $deps = @('PySide6-Essentials==6.8.3','shiboken6==6.8.3','sounddevice==0.5.2','cffi==2.1.1','pycparser==3.12','pywin32==310')
    if ($Tests) {
        $deps += 'piper-tts==1.3.0','espeakng-loader==0.2.4'
        $base = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/irina/medium/ru_RU-irina-medium'
        Get-VerifiedFile "$base.onnx" .local/voice.onnx 4B728CB782E535C3042DF35A7F29C08A720E72CEB3AD681D5BC786DB4011FADD
        Get-VerifiedFile "$base.onnx.json" .local/voice.onnx.json F525573FBC96F2F8C07CB4A1299496BD1AEE3B807C81A27F408A6A282310491F
    }
    .local/py/python.exe -m pip --isolated install --disable-pip-version-check --only-binary=:all: --target .local/py --upgrade @deps
    if ($LASTEXITCODE) { throw 'Wheel installation failed' }
    Get-VerifiedFile https://api.nuget.org/v3-flatcontainer/vosk/0.3.38/vosk.0.3.38.nupkg .local/vosk.zip D01F96E306F3B6ABD68BD0EEF6D8AACB15C870B7873A74074C775B13DD50397F
    Expand-Local .local/vosk.zip .local
    Copy-Item .local/build/lib/win-x64/*.dll bin -Force
    $models = @{
        'ru-0.22'='961D5FF98A17F4AA6DE69864D0AA71FA5BAC682301D2B5D17A3F24C5C99A46D4'
        'en-us-0.15'='30F26242C4EB449F948E42CB302DD7A686CB29A3423A8367F99FF41780942498'
        'pl-0.22'='C4CD16498EA544F446F9E9A55CBD602B71CFE5A2B6F2B0834D81E1B6FCE15F0D'
    }
    foreach ($m in $models.Keys) {
        Get-VerifiedFile "https://alphacephei.com/vosk/models/vosk-model-small-$m.zip" ".local/$m.zip" $models[$m]
        Expand-Local ".local/$m.zip" .local
        Add-Content -Encoding ascii ".local/vosk-model-small-$m/conf/model.conf" '--frames-per-chunk=6'
    }
    .local/py/python.exe -c "import imperio; print('Imperio dependencies ready')"
    if ($LASTEXITCODE) { throw 'Import check failed' }
} finally { Pop-Location }
