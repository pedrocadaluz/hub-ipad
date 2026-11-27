param([ValidateSet('painel', 'desligar', 'atalhos')][string]$Acao = 'painel')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$repo = Split-Path -Parent $PSScriptRoot
try {
    if ($Acao -eq 'atalhos') {
        & (Join-Path $PSScriptRoot 'criar-atalhos.ps1')
        [System.Windows.Forms.MessageBox]::Show('Atalhos criados na Area de Trabalho.', 'Hub iPad') | Out-Null
        exit 0
    }
    . (Join-Path $PSScriptRoot 'python.ps1')
    $pythonw = Resolve-HubPythonw
    $argumentos = Get-HubArgumentos $Acao
    Start-Process -FilePath $pythonw -ArgumentList $argumentos -WorkingDirectory $repo -WindowStyle Hidden
} catch {
    [System.Windows.Forms.MessageBox]::Show('Nao foi possivel abrir o Hub. Confira se a pasta do programa esta completa e tente novamente.', 'Hub iPad') | Out-Null
    exit 1
}
