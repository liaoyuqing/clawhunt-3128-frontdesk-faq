$base = 'E' + [char]58 + [char]92 + [char]0x0041 + [char]0x0049 + [char]0x63a5 + [char]0x5355
Write-Output ('base=' + $base)
Set-Location $base
Write-Output ('cwd=' + (Get-Location).Path)
$dsh = Join-Path $base '.dsh'
Write-Output ('dsh_exists=' + (Test-Path $dsh))
Write-Output ('ascii=' + (($base.ToCharArray() | ForEach-Object { [int]$_ }) -join ','))