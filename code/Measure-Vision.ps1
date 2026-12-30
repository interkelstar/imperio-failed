param([ValidateSet('flm','gemma','explicit','stock')][string]$Name='flm')
$root=(Resolve-Path .local/rai).Path
$sdk="$root\image\PFiles64\RyzenAI\1.9.0"
$oldPath=$env:Path
$oldSdk=$env:RYZEN_AI_INSTALLATION_PATH
try {
    if ($Name -eq 'flm') {
        $py=(Resolve-Path .local/py/python.exe).Path
        $arguments='-u src/flm_pair.py'
    } else {
        $env:RYZEN_AI_INSTALLATION_PATH=$sdk
        $env:Path="$sdk\deployment;$oldPath"
        $py="$root\py\python.exe"
        $arguments="-u src/rai_worker.py $Name"
    }
    $p=Start-Process -FilePath $py -ArgumentList $arguments -RedirectStandardOutput "$root\$Name.out" -RedirectStandardError "$root\$Name.err" -WindowStyle Hidden -PassThru
    $samples=while (!$p.HasExited) {
        $ids=@($p.Id)
        if ($Name -eq 'flm') {
            $ids+=@(Get-Content "$root\$Name.out" | Where-Object {$_ -match '^PID [0-9]+$'} | ForEach-Object {[int]($_.Split(' ')[1])})
        }
        (Get-Counter '\GPU Engine(*)\Utilization Percentage' -ErrorAction Ignore).CounterSamples | ForEach-Object {
            if ($_.InstanceName -match '^pid_(\d+)_(.*)' -and $ids -contains [int]$Matches[1]) {
                [pscustomobject]@{Engine=$Matches[2];Util=$_.CookedValue}
            }
        }
    }
    $samples | Export-Csv -NoTypeInformation "$root\$Name.counters"
    $samples | Sort-Object Util -Descending | Select-Object -First 2
    Get-Content "$root\$Name.out" -Tail 4
    if ($p.ExitCode) {Get-Content "$root\$Name.err" -Tail 8; throw 'Inference failed'}
} finally {
    $env:Path=$oldPath
    $env:RYZEN_AI_INSTALLATION_PATH=$oldSdk
}
