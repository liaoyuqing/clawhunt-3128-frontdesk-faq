$cs = @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class CredTokA {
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
      throw new Exception("credential blob not ASCII in utf8/utf16");
    } finally { CredFree(ptr); }
  }
}

'@
Add-Type -TypeDefinition $cs -Language CSharp
$env:GITHUB_TOKEN = [CredTokA]::Get('git:https://github.com')
$base = 'E' + [char]58 + [char]92 + [char]0x0041 + [char]0x0049 + [char]0x63a5 + [char]0x5355
$js = Join-Path $base '.dsh/skills/clawhunt-bidding/scripts/repo-queue.mjs'
Write-Output ('js_exists=' + (Test-Path $js))
$q = [char]34
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = 'node'
$psi.Arguments = $q + $js + $q + ' run --timeout 100000'
$psi.UseShellExecute = $false
$psi.WorkingDirectory = $base
$psi.EnvironmentVariables['GITHUB_TOKEN'] = $env:GITHUB_TOKEN
$pr = [Diagnostics.Process]::Start($psi)
$pr.WaitForExit()
Write-Output ('worker_exit=' + $pr.ExitCode)