param([Parameter(ValueFromRemainingArguments=$true)][string[]]$CmdArgs)
$src = @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class CredTok5 {
  [StructLayout(LayoutKind.Sequential)]
  public struct CREDENTIAL {
    public uint Flags; public uint Type; public IntPtr TargetName; public IntPtr Comment;
    public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
    public uint CredentialBlobSize; public IntPtr CredentialBlob;
    public uint Persist; public uint AttributeCount; public IntPtr Attributes;
    public IntPtr TargetAlias; public IntPtr UserName;
  }
  [DllImport("advapi32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern bool CredRead(string target, int type, int flags, out IntPtr credential);
  [DllImport("advapi32.dll", SetLastError=true)]
  static extern bool CredFree(IntPtr cred);
  static bool Ascii(string s) { foreach (char ch in s) { if (ch < 32 || ch > 126) return false; } return true; }
  public static string Get(string target) {
    IntPtr ptr;
    if (!CredRead(target, 1, 0, out ptr)) throw new Exception("CredRead failed " + Marshal.GetLastWin32Error());
    try {
      CREDENTIAL c = (CREDENTIAL)Marshal.PtrToStructure(ptr, typeof(CREDENTIAL));
      byte[] blob = new byte[c.CredentialBlobSize];
      Marshal.Copy(c.CredentialBlob, blob, 0, (int)c.CredentialBlobSize);
      string u8 = Encoding.UTF8.GetString(blob);
      if (Ascii(u8)) return u8;
      string u16 = Encoding.Unicode.GetString(blob);
      if (Ascii(u16)) return u16;
      throw new Exception("credential blob not ASCII");
    } finally { CredFree(ptr); }
  }
}
"@
Add-Type -TypeDefinition $src -Language CSharp
$env:GITHUB_TOKEN = [CredTok5]::Get("git:https://github.com")
$root = (Get-Location).Path
$js = Join-Path $root ".dsh/skills/clawhunt-bidding/scripts/repo-queue.mjs"
Write-Output ("script=" + $js)
Write-Output ("toklen=" + $env:GITHUB_TOKEN.Length)
Write-Output ("target_exists=" + (Test-Path $js) + " argc=" + $CmdArgs.Count + " argv=" + ($CmdArgs -join "|"))
$env:GITHUB_TOKEN = $env:GITHUB_TOKEN
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = 'node.exe'
$psi.EnvironmentVariables['GITHUB_TOKEN'] = $env:GITHUB_TOKEN
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.Arguments = '"' + $js + '" "' + ($CmdArgs -join '" "') + '"'
$pr = [Diagnostics.Process]::Start($psi)
$so = $pr.StandardOutput.ReadToEnd()
$se = $pr.StandardError.ReadToEnd()
$pr.WaitForExit()
foreach ($line in ($so -split "`n")) { Write-Output ("OUT|" + $line) }
foreach ($line in ($se -split "`n")) { Write-Output ("ERR|" + $line) }
Write-Output ('exit=' + $pr.ExitCode)
# debug: dump first bytes
