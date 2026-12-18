# Build an isolated runtime from an existing administrative SDK image and signed Python.
$ErrorActionPreference='Stop'
$root=(Resolve-Path .local/rai).Path
$sdk="$root\image\PFiles64\RyzenAI\1.9.0"
if (!(Test-Path "$sdk\LLM\example\vlm\vlm_run.py")) {throw 'Extract the AMD SDK first (docs/rai.md)'}
if ((Get-AuthenticodeSignature .local/py/python.exe).Status -ne 'Valid') {throw 'Python signature error'}
New-Item -ItemType Directory -Force "$root\py" | Out-Null
Copy-Item .local/py/*.dll,.local/py/*.pyd,.local/py/python.exe,.local/py/python312.zip "$root\py"
"python312.zip`n.`n..\site`n..\image\PFiles64\RyzenAI\1.9.0\LLM\example\vlm`nimport site" | Set-Content -Encoding ascii "$root\py\python312._pth"
$py="$root\py\python.exe"
$uv="$sdk\uv.exe"
$wheels=Get-ChildItem "$sdk\onnxruntime*.whl","$sdk\ryzenai_dynamic*.whl" | ForEach-Object FullName
& $uv pip install --cache-dir "$root\cache" --target "$root\site" --python $py --only-binary=:all: --no-deps @wheels numpy==2.5.3 pillow==13.0.0 psutil==7.2.2
if ($LASTEXITCODE) {throw 'SDK dependencies failed'}
& $uv pip install --cache-dir "$root\cache" --target "$root\inspect" --python $py --only-binary=:all: onnx==1.22.0
if ($LASTEXITCODE) {throw 'ONNX inspection dependencies failed'}
if (!(Test-Path .local/amd/genai_config.json)) {throw 'Install the AMD model first'}
$q="$root\explicit"
New-Item -ItemType Directory -Force $q | Out-Null
Copy-Item .local/amd/* $q
$c=Get-Content "$q\genai_config.json" -Raw | ConvertFrom-Json
$c.model.decoder.session_options.provider_options=@(@{RyzenAI=@{hybrid_opt_max_seq_length='4096';hybrid_opt_token_backend='npu';external_data_file='text.onnx.data'}})
[IO.File]::WriteAllText("$q\genai_config.json",($c | ConvertTo-Json -Depth 20))
& $py src/graph_audit.py
if ($LASTEXITCODE) {throw 'External data audit failed'}
