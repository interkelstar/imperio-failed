param([ValidateSet('font','tabs','desk','color')][string]$Kind)
$ErrorActionPreference = 'Stop'
if ($Kind -eq 'desk') {
    Add-Type -AssemblyName PresentationFramework
    $window = New-Object Windows.Window
    $window.Title = 'Studio'
    $window.Width = 430
    $window.Height = 390
    $stack = New-Object Windows.Controls.StackPanel
    $window.Content = $stack
    $heading = New-Object Windows.Controls.TextBlock
    $heading.Text = 'Home'
    $stack.Children.Add($heading) | Out-Null
    $options = New-Object Windows.Controls.StackPanel
    foreach ($name in ('Library','Playback','History','Captions' | Sort-Object {Get-Random})) {
        $button = New-Object Windows.Controls.Button
        $button.Content = $name
        $button.Height = 42
        $button.Add_Click({
            $heading.Text = $this.Content
            $options.Children.Clear()
            foreach ($label in $pages[$this.Content]) {
                $box = New-Object Windows.Controls.CheckBox
                $box.Content = $label
                $box.Height = 35
                $options.Children.Add($box) | Out-Null
            }
        })
        $stack.Children.Add($button) | Out-Null
    }
    $pages = @{Playback=@('Repeat','Shuffle'); Captions=@('Large text','High contrast')}
    $stack.Children.Add($options) | Out-Null
    $window.Add_ContentRendered({$window.Activate() | Out-Null})
    $window.ShowDialog() | Out-Null
} else {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.Application]::EnableVisualStyles()
    if ($Kind -eq 'color') {
        $dialog = New-Object System.Windows.Forms.ColorDialog
        $dialog.ShowDialog() | Out-Null
        return
    }
    if ($Kind -eq 'font') {
        $dialog = New-Object System.Windows.Forms.FontDialog
        $dialog.ShowDialog() | Out-Null
        return
    }
    $form = New-Object System.Windows.Forms.Form
    $form.Text = 'Planner'
    $form.Width = 550
    $form.Height = 300
    $tabs = New-Object System.Windows.Forms.TabControl
    $tabs.Dock = 'Fill'
    $form.Controls.Add($tabs)
    $pages = @{Calendar=@('Week numbers','Holidays'); Map=@('Traffic','Satellite view'); Notes=@('Word wrap')}
    $tabs.TabPages.Add('Home')
    foreach ($key in ($pages.Keys | Sort-Object {Get-Random})) {
        $page = New-Object System.Windows.Forms.TabPage
        $page.Text = $key
        $tabs.TabPages.Add($page)
        $y = 30
        foreach ($label in $pages[$key]) {
            $box = New-Object System.Windows.Forms.CheckBox
            $box.Text = $label
            $box.AutoSize = $true
            $box.Top = $y
            $box.Left = 25
            $page.Controls.Add($box)
            $y += 45
        }
    }
    $form.Add_Shown({$form.Activate()})
    $form.ShowDialog() | Out-Null
}
