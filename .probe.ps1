$js = 'E:\AI接单\.dsh\skills\clawhunt-bidding\scripts\repo-queue.mjs'
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = 'node.exe'
$psi.Arguments = '"' + $js + '" "worker"'
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$pr = [Diagnostics.Process]::Start($psi)
Write-Output ("OUT:" + $pr.StandardOutput.ReadToEnd())
Write-Output ("ERR:" + $pr.StandardError.ReadToEnd())
$pr.WaitForExit()
Write-Output ('exit=' + $pr.ExitCode)