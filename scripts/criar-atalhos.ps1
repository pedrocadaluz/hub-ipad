param([string]$Destino = [Environment]::GetFolderPath('Desktop'))
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath $Destino)) {
    New-Item -ItemType Directory -Path $Destino | Out-Null
}
$shell = New-Object -ComObject WScript.Shell
foreach ($nome in @('Hub iPad', 'Hub iPad - Desligar')) {
    $atalho = $shell.CreateShortcut((Join-Path $Destino ($nome + '.lnk')))
    $atalho.TargetPath = Join-Path $repo ($nome + '.bat')
    $atalho.WorkingDirectory = $repo
    $atalho.IconLocation = Join-Path $repo 'assets/hub.ico'
    $atalho.WindowStyle = 7
    $atalho.Save()
}
