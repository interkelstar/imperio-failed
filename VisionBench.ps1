param([string]$Model = 'qwen3.5:0.8b')
$job=Start-Job -ScriptBlock {param($cwd,$model) Set-Location $cwd; .local/py/python.exe -X utf8 -u src/vision_check.py $model} -ArgumentList "$PWD",$Model
$stats=while ($job.State -eq 'Running') {
    $procs=Get-Process flm -ErrorAction Ignore
    (Get-Counter '\GPU Engine(*)\Utilization Percentage' -ErrorAction Ignore).CounterSamples | ForEach-Object {
        if ($_.CookedValue -gt 0.1 -and $_.InstanceName -match '^pid_(\d+)_.*engtype_compute') {
            if ($procs.Id -contains [int]$Matches[1]) { [pscustomobject]@{Process=$Matches[1];Util=$_.CookedValue} }
        }
    }
}
Receive-Job $job
$stats | Sort-Object Util -Descending | Select-Object -First 1
Remove-Job $job
