param([string]$Destino = [Environment]::GetFolderPath('Desktop'))
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'python.ps1')
$pythonw = Resolve-HubPythonw
$aumid = 'Hub.iPad.Painel'
# O mesmo ID do processo permite agrupar janela e atalho fixado.
# https://learn.microsoft.com/windows/win32/properties/props-system-appusermodel-id
try {
    if (-not ('HubShortcutProperties' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class HubShortcutProperties {
    [StructLayout(LayoutKind.Sequential)]
    public struct PropertyKey { public Guid fmtid; public uint pid; }
    [StructLayout(LayoutKind.Explicit, Size=24)]
    public struct PropVariant {
        [FieldOffset(0)] public ushort vt;
        [FieldOffset(8)] public IntPtr value;
    }
    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IPropertyStore {
        void GetCount(out uint count);
        void GetAt(uint index, out PropertyKey key);
        void GetValue(ref PropertyKey key, out PropVariant value);
        void SetValue(ref PropertyKey key, ref PropVariant value);
        void Commit();
    }
    [DllImport("shell32.dll", CharSet=CharSet.Unicode, PreserveSig=false)]
    static extern void SHGetPropertyStoreFromParsingName(string path, IntPtr bind, uint flags,
        ref Guid iid, out IPropertyStore store);
    public static void SetAppId(string path, string appId) {
        IPropertyStore store;
        Guid iid = typeof(IPropertyStore).GUID;
        SHGetPropertyStoreFromParsingName(path, IntPtr.Zero, 2, ref iid, out store);
        PropVariant value = new PropVariant { vt = 31, value = Marshal.StringToCoTaskMemUni(appId) };
        try {
            PropertyKey key = new PropertyKey { fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), pid = 5 };
            store.SetValue(ref key, ref value);
            store.Commit();
        } finally {
            Marshal.FreeCoTaskMem(value.value);
            Marshal.ReleaseComObject(store);
        }
    }
}
'@
    }
} catch { Write-Warning "Nao foi possivel carregar o AppUserModelID: $($_.Exception.Message)" }
if (-not (Test-Path -LiteralPath $Destino)) {
    New-Item -ItemType Directory -Path $Destino | Out-Null
}
$shell = New-Object -ComObject WScript.Shell
foreach ($nome in @('Hub iPad', 'Hub iPad - Desligar')) {
    $caminho = Join-Path $Destino ($nome + '.lnk')
    # Recriar remove tambem propriedades herdadas dos antigos atalhos para BAT.
    if (Test-Path -LiteralPath $caminho) { Remove-Item -LiteralPath $caminho }
    $atalho = $shell.CreateShortcut($caminho)
    $atalho.TargetPath = $pythonw
    $acao = if ($nome -eq 'Hub iPad') { 'painel' } else { 'desligar' }
    $atalho.Arguments = Get-HubArgumentos $acao
    $atalho.WorkingDirectory = $repo
    $atalho.IconLocation = Join-Path $repo 'assets/hub.ico'
    $atalho.WindowStyle = 1
    $atalho.Save()
    try { [HubShortcutProperties]::SetAppId($caminho, $aumid) }
    catch { Write-Warning "Atalho criado sem AppUserModelID: $($_.Exception.Message)" }
}
