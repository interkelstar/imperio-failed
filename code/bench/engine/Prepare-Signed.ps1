#requires -Version 7.2
# Developer-only staging from the two reviewed b13219 files in .local/signed-runtime.
# The release URL and the hashes of both inputs are recorded in signed.md.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$source = Join-Path $root '.local/signed-runtime'
$exe = Join-Path $source 'llama-b13219.exe'
$target = Join-Path $root '.local/desk-engine/signed'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$hashes = [ordered]@{
    'llama-app.exe' = '4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f'
    'llama-LICENSES.txt' = '87c9cbe37652a101dd654b31f4ca9566d98b43516a9c5e17a33b2c3588ec2fe8'
    'Support-LICENSES.txt' = 'ddcd289c82abafc14a8cc4f13f8f23034d1928edb93c11355a9652eaad28642a'
    'NOTICE-SIGNED.txt' = 'c59a68de9c2a087d1480e8dd28f7fb3fe0f9e4bab07eae3dbdc6b567b5d30d99'
}
$llama='https://raw.githubusercontent.com/ggml-org/llama.cpp/e3473aa5c01f53482aaa1bb5174e26673faf2ccf'
$zig='https://codeberg.org/ziglang/zig/raw/tag/0.17.1'
$vk='https://raw.githubusercontent.com/KhronosGroup/Vulkan-Headers/vulkan-sdk-1.4.363.0'
$licenses=[ordered]@{
    'llama-install.sh'='https://raw.githubusercontent.com/ggml-org/llama-install.sh/932f32e1b66ef2ca893923308dd5dbfc4bc26d97/LICENSE'
    'xxHash'="$llama/vendor/hash/xxhash/LICENSE"
    'rotate-bits'="$llama/vendor/hash/rotate-bits/LICENSE.md"
    'SHA-256'="$llama/vendor/hash/sha256/LICENSE"
    'sheredom/subprocess.h'='https://raw.githubusercontent.com/sheredom/subprocess.h/0dccaa9aa176dd6d7ef8afeca3c18d6e80a32795/LICENSE'
    'miniaudio'='https://raw.githubusercontent.com/ggml-org/llama.cpp/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/vendor/miniaudio/miniaudio.h'
    'Vulkan Headers'="$vk/LICENSE.md"
    'Vulkan Headers MIT'="$vk/LICENSES/MIT.txt"
    'SPIR-V Headers'='https://raw.githubusercontent.com/KhronosGroup/SPIRV-Headers/vulkan-sdk-1.4.363.0/LICENSE'
    'Zig'="$zig/LICENSE"
    'LLVM libc++'="$zig/lib/libcxx/LICENSE.TXT"
    'LLVM libc++abi'="$zig/lib/libcxxabi/LICENSE.TXT"
    'LLVM libunwind'="$zig/lib/libunwind/LICENSE.TXT"
    'MinGW-w64'="$zig/lib/libc/mingw/COPYING"
}

function Confirm-SignedFile([string]$Path, [string]$Digest) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Digest) {
        throw "Unexpected SHA-256 for $Path"
    }
}

function Confirm-Publisher([string]$Path) {
    Confirm-SignedFile $Path $hashes['llama-app.exe']
    $auth = Get-AuthenticodeSignature -LiteralPath $Path
    if ($auth.Status -ne 'Valid' -or $auth.SignatureType -ne 'Authenticode' -or
        $auth.SignerCertificate.Thumbprint -ne '53E9BB61CF253E6BF218480852B5ADD2FA288006' -or
        !$auth.TimeStamperCertificate) {
        throw 'Signed Hugging Face b13219 release required'
    }
}

function Get-EmbeddedNotices {
    $info = [Diagnostics.ProcessStartInfo]::new($exe, 'licenses')
    $info.WorkingDirectory = $source
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $info.RedirectStandardError = $true
    $info.Environment.Clear()
    $info.Environment['SYSTEMROOT'] = $env:SystemRoot
    $info.Environment['WINDIR'] = $env:WINDIR
    $info.Environment['PATH'] = Join-Path $env:SystemRoot 'System32'
    $info.Environment['HF_HUB_OFFLINE'] = '1'
    $proc = [Diagnostics.Process]::Start($info)
    $out = [IO.MemoryStream]::new()
    try {
        $copy = $proc.StandardOutput.BaseStream.CopyToAsync($out)
        $err = $proc.StandardError.ReadToEndAsync()
        if (!$proc.WaitForExit(15000)) {
            $proc.Kill()
            $proc.WaitForExit()
            throw 'Timed out printing notices'
        }
        [void]$copy.GetAwaiter().GetResult()
        if ($proc.ExitCode -ne 0 -or $err.GetAwaiter().GetResult().Length) {
            throw 'Failed to read embedded notices'
        }
        return ,$out.ToArray()
    } finally {
        $out.Dispose()
        $proc.Dispose()
    }
}

function Get-SupportNotices {
    $client = [Net.Http.HttpClient]::new()
    $client.Timeout = [TimeSpan]::FromSeconds(30)
    $text = [Text.StringBuilder]::new()
    try {
        foreach ($item in $licenses.GetEnumerator()) {
            $bytes = $client.GetByteArrayAsync($item.Value).GetAwaiter().GetResult()
            $body = $utf8.GetString($bytes).Replace("`r`n", "`n")
            if ($item.Key -eq 'miniaudio') {
                # The header's license block is newer than its standalone LICENSE.
                $start = $body.LastIndexOf('This software is available as a choice of the following licenses.')
                $end = $body.LastIndexOf('*/')
                if ($start -lt 0 -or $end -le $start) {throw 'No miniaudio license block'}
                $body = $body.Substring($start, $end-$start)
            }
            [void]$text.Append("$($item.Key)`n$($item.Value)`n`n$($body.TrimEnd())`n`n")
        }
        return ,$utf8.GetBytes($text.ToString())
    } finally {
        $client.Dispose()
    }
}

foreach ($path in '.local', '.local/desk-engine', '.local/signed-runtime', '.local/desk-engine/signed') {
    $dir = Join-Path $root $path
    if (Test-Path -LiteralPath $dir) {
        $entry = Get-Item -LiteralPath $dir -Force
        if (!$entry.PSIsContainer -or ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Unexpected directory $path"
        }
    }
}
Confirm-SignedFile "$exe.zst" 'e514e9b4f427f774b4428d6890b10889309b94586a6ceb71875865248e8c1801'
Confirm-Publisher $exe
if (Test-Path -LiteralPath $target) {
    foreach ($entry in Get-ChildItem -LiteralPath $target -Force) {
        if ($entry.PSIsContainer -or !$hashes.Contains($entry.Name) -or
            ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Unexpected entry in signed output directory'
        }
        Confirm-SignedFile $entry.FullName $hashes[$entry.Name]
    }
}

# Check every payload before creating files. Reuse an exact staged set offline.
$payload = @{}
foreach ($name in $hashes.Keys) {
    if (Test-Path -LiteralPath (Join-Path $target $name)) { continue }
    switch ($name) {
        'llama-app.exe' { $bytes = [IO.File]::ReadAllBytes($exe) }
        'llama-LICENSES.txt' { $bytes = Get-EmbeddedNotices }
        'Support-LICENSES.txt' { $bytes = Get-SupportNotices }
        'NOTICE-SIGNED.txt' {
            $notice = [IO.File]::ReadAllText((Join-Path $PSScriptRoot $name), $utf8)
            $bytes = $utf8.GetBytes($notice.Replace("`r`n", "`n"))
        }
    }
    if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) -ne $hashes[$name]) {
        throw "Unexpected payload for $name"
    }
    $payload[$name] = $bytes
}
[void][IO.Directory]::CreateDirectory($target)
foreach ($name in $hashes.Keys) {
    $file = Join-Path $target $name
    if ($payload.ContainsKey($name)) {
        $stream = [IO.File]::Open($file, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        try { $stream.Write($payload[$name]) } finally { $stream.Dispose() }
    }
    Confirm-SignedFile $file $hashes[$name]
}
Confirm-Publisher (Join-Path $target 'llama-app.exe')
Write-Output 'Signed b13219 and license notices verified'
