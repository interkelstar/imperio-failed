$lms = "$HOME\.lmstudio\bin\lms.exe"
$prompt = 'Return just one label from second_pdf, latest_pdf, downloads, bluetooth, unknown for: Open downloads and show the latest PDF, actually the second latest PDF.'
foreach ($mode in 'off','max') {
    & $lms load qwen3-4b-instruct-2507 --gpu $mode --identifier imperio-bench -c 2048 --ttl 90 -y
    if ($LASTEXITCODE) { break }
    try {
        foreach ($i in 1..4) {
            & $lms chat imperio-bench -p $prompt --stats --dont-fetch-catalog
        }
    } finally { & $lms unload imperio-bench }
}
