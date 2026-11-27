' Compatibilidade para os BATs. Os atalhos LNK usam pythonw diretamente.
Option Explicit
Dim shell, fs, repo, acao, argumentos, candidato, pasta, base, resultado, temporario, arquivo
Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
repo = fs.GetParentFolderName(fs.GetParentFolderName(WScript.ScriptFullName))
shell.CurrentDirectory = repo
acao = "painel"
If WScript.Arguments.Count > 0 Then acao = WScript.Arguments(0)
If acao = "atalhos" Then
    resultado = shell.Run("powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File " & Q(repo & "\scripts\criar-atalhos.ps1"), 0, True)
    If resultado = 0 Then
        MsgBox "Atalhos criados na Area de Trabalho.", vbInformation, "Hub iPad"
    Else
        MsgBox "Nao foi possivel criar os atalhos. Confira o Python 3.9 ou superior e a pasta do programa." & vbCrLf & "https://www.python.org/downloads/windows/", vbExclamation, "Hub iPad"
    End If
    WScript.Quit resultado
End If
argumentos = "-m hub.painel"
If acao = "desligar" Then argumentos = argumentos & " --desligar"
For Each pasta In Split(shell.ExpandEnvironmentStrings("%PATH%"), ";")
    pasta = Replace(pasta, Chr(34), "")
    If Len(pasta) > 0 Then Tentar fs.BuildPath(pasta, "python.exe")
Next
base = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python"
If fs.FolderExists(base) Then Buscar base
' O launcher py tambem e executado oculto; arquivo transitorio apenas no repo.
temporario = fs.BuildPath(repo, fs.GetTempName)
On Error Resume Next
resultado = shell.Run("py.exe -3 -c " & Q("import pathlib,sys; pathlib.Path(sys.argv[1]).write_text(sys.executable, encoding='utf-8')") & " " & Q(temporario), 0, True)
On Error GoTo 0
If fs.FileExists(temporario) Then
    ' ADODB evita perder acentos no caminho gravado em UTF-8 pelo Python.
    Set arquivo = CreateObject("ADODB.Stream")
    arquivo.Type = 2
    arquivo.Charset = "utf-8"
    arquivo.Open
    arquivo.LoadFromFile temporario
    candidato = arquivo.ReadText
    arquivo.Close
    fs.DeleteFile temporario
    Tentar candidato
End If
MsgBox "Instale o Python 3.9 ou superior (com pythonw.exe) para usar o Hub." & vbCrLf & "https://www.python.org/downloads/windows/", vbExclamation, "Hub iPad"
WScript.Quit 1

Function Q(texto)
    Q = Chr(34) & texto & Chr(34)
End Function

Sub Buscar(caminho)
    Dim subpasta
    Tentar fs.BuildPath(caminho, "python.exe")
    For Each subpasta In fs.GetFolder(caminho).SubFolders
        Buscar subpasta.Path
    Next
End Sub

Sub Tentar(python)
    Dim pythonw, codigo
    If InStr(1, python, "WindowsApps", vbTextCompare) > 0 Then Exit Sub
    If Not fs.FileExists(python) Then Exit Sub
    pythonw = fs.BuildPath(fs.GetParentFolderName(python), "pythonw.exe")
    If Not fs.FileExists(pythonw) Then Exit Sub
    On Error Resume Next
    Err.Clear
    codigo = shell.Run(Q(python) & " -c " & Q("import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)"), 0, True)
    If Err.Number <> 0 Then
        Err.Clear
        On Error GoTo 0
        Exit Sub
    End If
    On Error GoTo 0
    If codigo <> 0 Then Exit Sub
    shell.Run Q(pythonw) & " " & argumentos, 1, False
    WScript.Quit 0
End Sub
