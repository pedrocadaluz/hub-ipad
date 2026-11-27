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
    $candidatos = @()
    $comando = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($comando) { $candidatos += $comando.Source }
    $candidatos += @(Get-ChildItem -LiteralPath (Join-Path $env:LOCALAPPDATA 'Programs/Python') -Filter python.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) { $candidatos += (& $py.Source -3 -c 'import sys; print(sys.executable)' 2>$null) }
    $pythonw = $null
    foreach ($candidato in ($candidatos | Select-Object -Unique)) {
        if (-not $candidato -or $candidato -like '*WindowsApps*') { continue }
        $semConsole = Join-Path (Split-Path -Parent $candidato) 'pythonw.exe'
        if (Test-Path -LiteralPath $semConsole) {
            & $candidato -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' 2>$null
            if ($LASTEXITCODE -eq 0) { $pythonw = $semConsole; break }
        }
    }
    if (-not $pythonw) {
        [System.Windows.Forms.MessageBox]::Show("Instale o Python 3.9 ou superior para usar o Hub.`nhttps://www.python.org/downloads/windows/", 'Hub iPad') | Out-Null
        exit 1
    }
    $argumentos = '-m hub.inicio'
    if ($Acao -eq 'desligar') { $argumentos += ' --desligar' }
    Start-Process -FilePath $pythonw -ArgumentList $argumentos -WorkingDirectory $repo -WindowStyle Hidden
} catch {
    [System.Windows.Forms.MessageBox]::Show('Nao foi possivel abrir o Hub. Confira se a pasta do programa esta completa e tente novamente.', 'Hub iPad') | Out-Null
    exit 1
}
