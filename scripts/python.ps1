# Descoberta compartilhada pelos atalhos e pelo abridor de compatibilidade.
function Test-HubPython([string]$Caminho) {
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $Caminho
    $info.Arguments = '-c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)"'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    try {
        $processo = [System.Diagnostics.Process]::Start($info)
        try {
            if (-not $processo.WaitForExit(10000)) { $processo.Kill(); return $false }
            return $processo.ExitCode -eq 0
        } finally { $processo.Dispose() }
    } catch { return $false }
}

function Resolve-HubPythonw([string[]]$Candidatos) {
    if (-not $PSBoundParameters.ContainsKey('Candidatos')) {
        $Candidatos = @()
        $comando = Get-Command python.exe -ErrorAction SilentlyContinue
        if ($comando) { $Candidatos += $comando.Source }
        $Candidatos += @(Get-ChildItem -LiteralPath (Join-Path $env:LOCALAPPDATA 'Programs/Python') -Filter python.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
        $py = Get-Command py.exe -ErrorAction SilentlyContinue
        if ($py) {
            $info = New-Object System.Diagnostics.ProcessStartInfo
            $info.FileName = $py.Source
            $info.Arguments = '-3 -c "import sys; print(sys.executable)"'
            $info.UseShellExecute = $false
            $info.CreateNoWindow = $true
            $info.RedirectStandardOutput = $true
            $info.RedirectStandardError = $true
            $processo = [System.Diagnostics.Process]::Start($info)
            try {
                if ($processo.WaitForExit(10000)) {
                    if ($processo.ExitCode -eq 0) { $Candidatos += $processo.StandardOutput.ReadToEnd().Trim() }
                } else { $processo.Kill() }
            } finally { $processo.Dispose() }
        }
    }
    foreach ($candidato in ($Candidatos | Select-Object -Unique)) {
        if (-not $candidato -or $candidato -like '*WindowsApps*') { continue }
        $pythonw = Join-Path (Split-Path -Parent $candidato) 'pythonw.exe'
        if ((Test-Path -LiteralPath $candidato -PathType Leaf) -and
            (Test-Path -LiteralPath $pythonw -PathType Leaf) -and (Test-HubPython $candidato)) {
            return $pythonw
        }
    }
    throw 'Instale o Python 3.9 ou superior (com pythonw.exe): https://www.python.org/downloads/windows/'
}

function Get-HubArgumentos([ValidateSet('painel', 'desligar')][string]$Acao = 'painel') {
    if ($Acao -eq 'desligar') { return '-m hub.painel --desligar' }
    return '-m hub.painel'
}
