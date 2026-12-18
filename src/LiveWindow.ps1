param([switch]$Changing,[switch]$Russian)
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.Application]::EnableVisualStyles()
$form=New-Object System.Windows.Forms.Form
$form.Text='Observatory'
$form.Width=600
$form.Height=320
$tabs=New-Object System.Windows.Forms.TabControl
$tabs.Dock='Fill'
$form.Controls.Add($tabs)
$tabs.TabPages.Add('Home')
$names=if ($Russian) { 'Календарь','Архив','Журнал','Погода' } else { 'Weather','Music','Books','Travel','Science' }
foreach ($name in ($names | Sort-Object {Get-Random})) {
    $tabs.TabPages.Add($name)
}
$status=New-Object System.Windows.Forms.Label
$status.Text='Loading'
$tabs.TabPages[0].Controls.Add($status)
$timer=New-Object System.Windows.Forms.Timer
$timer.Interval=3400
$timer.Add_Tick({
    $timer.Stop()
    $tabs.TabPages.Add('News')
    $status.Text='Ready'
})
$form.Add_Shown({
    $form.Activate()
    if ($Changing) { $timer.Start() }
})
$form.ShowDialog() | Out-Null
