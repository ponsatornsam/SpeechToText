# Simple Splash Screen for Speech to Text
# Uses app_icon.png as the logo (the one you specified for splash)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$imgPath = Join-Path $PSScriptRoot "app_icon.png"

if (-not (Test-Path $imgPath)) {
    Write-Host "ไม่พบไฟล์โลโก้: $imgPath"
    exit
}

$form = New-Object System.Windows.Forms.Form
$form.Text = ""
$form.Size = New-Object System.Drawing.Size(320, 340)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "None"
$form.TopMost = $true
$form.BackColor = [System.Drawing.Color]::FromArgb(63, 66, 243)

$pic = New-Object System.Windows.Forms.PictureBox
$pic.Image = [System.Drawing.Image]::FromFile($imgPath)
$pic.SizeMode = "Zoom"
$pic.Size = New-Object System.Drawing.Size(260, 260)
$pic.Location = New-Object System.Drawing.Point(30, 15)
$form.Controls.Add($pic)

# Force show and refresh
$form.Show()
[System.Windows.Forms.Application]::DoEvents()
Start-Sleep -Milliseconds 1500
$form.Close()