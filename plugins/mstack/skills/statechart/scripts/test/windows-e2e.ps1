#Requires -Version 7
# Runs the statechart launcher on native Windows the way the skill documents it
# (node --disable-warning=ExperimentalWarning statechart.ts ...) and records each check.
# Modes: tla (default) and lean need a pinned TLC jar (TLA2TOOLS) or Lean (LEAN_SYSROOT).
# mise leaves both unset, so the first run installs Java and TLC through mise.
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$Scripts,
  [Parameter(Mandatory)][string]$Work,
  [ValidateSet('tla', 'lean', 'mise')][string]$Mode = 'tla',
  [string]$SummaryPath = $env:GITHUB_STEP_SUMMARY
)
$ErrorActionPreference = 'Stop'
$Scripts = (Resolve-Path $Scripts).Path
New-Item -ItemType Directory -Force $Work | Out-Null
$Work = (Resolve-Path $Work).Path
$entry = Join-Path $Scripts 'statechart.ts'
$corpus = Join-Path $Scripts 'test/corpus'
$utf8 = [System.Text.UTF8Encoding]::new($false)
$results = [System.Collections.Generic.List[object]]::new()

function Add-Result([string]$Name, [string]$Status, [string]$Evidence) {
  $results.Add([pscustomobject]@{ Name = $Name; Status = $Status; Evidence = $Evidence })
  Write-Host "[$Status] $Name :: $Evidence"
}

function Check([string]$Name, [scriptblock]$Body) {
  Write-Host "::group::$Name"
  try {
    $evidence = & $Body
    if ($evidence -is [pscustomobject] -and $evidence.PSObject.Properties['Status']) {
      Add-Result $Name $evidence.Status $evidence.Evidence
    } else {
      Add-Result $Name 'pass' ([string]$evidence)
    }
  } catch {
    Add-Result $Name 'fail' ($_.Exception.Message + ' @ line ' + $_.InvocationInfo.ScriptLineNumber)
  }
  Write-Host '::endgroup::'
}

function Assert($Condition, [string]$Message) {
  if (-not $Condition) { throw $Message }
}

function Read-Text([string]$Path) {
  $stream = [System.IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite, Delete')
  try { [System.IO.StreamReader]::new($stream, $utf8).ReadToEnd() } finally { $stream.Dispose() }
}
function Norm([string]$Text) { $Text -replace "`r`n", "`n" }
function Short([string]$Text, [int]$Max = 300) {
  $one = ($Text -replace '\s+', ' ').Trim()
  if ($one.Length -gt $Max) { $one.Substring(0, $Max) + '...' } else { $one }
}

function Wait-Until([scriptblock]$Condition, [int]$Seconds) {
  $deadline = [DateTime]::UtcNow.AddSeconds($Seconds)
  while ([DateTime]::UtcNow -lt $deadline) {
    if (& $Condition) { return $true }
    Start-Sleep -Milliseconds 200
  }
  return [bool](& $Condition)
}

function Invoke-Statechart {
  param([string[]]$Arguments, [hashtable]$Env = @{}, [int]$TimeoutSec = 180, [string]$Cwd = $Work)
  $psi = [System.Diagnostics.ProcessStartInfo]::new('node')
  foreach ($a in (@('--disable-warning=ExperimentalWarning', $entry) + $Arguments)) { $psi.ArgumentList.Add($a) }
  $psi.WorkingDirectory = $Cwd
  $psi.UseShellExecute = $false
  $psi.CreateNoWindow = $true
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError = $true
  $psi.StandardOutputEncoding = $utf8
  $psi.StandardErrorEncoding = $utf8
  foreach ($key in $Env.Keys) {
    if ($null -eq $Env[$key]) { [void]$psi.Environment.Remove($key) } else { $psi.Environment[$key] = [string]$Env[$key] }
  }
  $clock = [System.Diagnostics.Stopwatch]::StartNew()
  $p = [System.Diagnostics.Process]::Start($psi)
  $outTask = $p.StandardOutput.ReadToEndAsync()
  $errTask = $p.StandardError.ReadToEndAsync()
  if (-not $p.WaitForExit($TimeoutSec * 1000)) {
    $p.Kill($true)
    throw "statechart did not finish in $TimeoutSec s: $(Short $errTask.Result)"
  }
  $p.WaitForExit()
  [pscustomobject]@{ Code = $p.ExitCode; Out = $outTask.Result; Err = $errTask.Result; Seconds = [math]::Round($clock.Elapsed.TotalSeconds, 1) }
}

function Copy-Case([string]$Name, [string]$Dest) {
  New-Item -ItemType Directory -Force $Dest | Out-Null
  foreach ($file in Get-ChildItem (Join-Path $corpus $Name) -File) {
    if ($file.Extension -in '.tla', '.cfg', '.mjs') { Copy-Item $file.FullName $Dest }
  }
}

function Assert-Same([string]$Actual, [string]$Expected, [string]$What) {
  $a = Norm (Read-Text $Actual)
  $e = Norm (Read-Text $Expected)
  Assert ($a -ceq $e) "$What differs from the committed $(Split-Path $Expected -Leaf)"
}

# The process helpers also run on POSIX, so the script can be exercised on a developer machine.
function Get-RunProcs([string]$Marker) {
  if ($IsWindows) {
    $all = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine } | ForEach-Object {
      [pscustomobject]@{ Id = [int]$_.ProcessId; Name = ($_.Name -replace '\.exe$', ''); Command = $_.CommandLine }
    }
  } else {
    $all = & ps -axww -o 'pid=,comm=,command=' | ForEach-Object {
      if ($_ -match '^\s*(\d+)\s+(\S+)\s+(.*)$') { [pscustomobject]@{ Id = [int]$Matches[1]; Name = (Split-Path $Matches[2] -Leaf); Command = $Matches[3] } }
    }
  }
  $all | Where-Object { $_.Id -ne $PID -and $_.Command.Contains($Marker) }
}

function Describe-Procs($Procs) {
  if (-not $Procs) { return 'none' }
  (($Procs | Group-Object Name | ForEach-Object { "$($_.Name) x$($_.Count)" }) -join ', ')
}

$ctrlSource = @'
using System;
using System.Runtime.InteropServices;
public static class CtrlC {
  [DllImport("kernel32.dll", SetLastError = true)] static extern bool FreeConsole();
  [DllImport("kernel32.dll", SetLastError = true)] static extern bool AttachConsole(uint pid);
  [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetConsoleCtrlHandler(IntPtr handler, bool add);
  [DllImport("kernel32.dll", SetLastError = true)] static extern bool GenerateConsoleCtrlEvent(uint ev, uint group);
  public static string Send(uint pid) {
    FreeConsole();
    if (!AttachConsole(pid)) return "AttachConsole failed, Win32 error " + Marshal.GetLastWin32Error();
    SetConsoleCtrlHandler(IntPtr.Zero, true);
    bool ok = GenerateConsoleCtrlEvent(0, 0);
    int err = Marshal.GetLastWin32Error();
    System.Threading.Thread.Sleep(1000);
    FreeConsole();
    return ok ? "sent" : "GenerateConsoleCtrlEvent failed, Win32 error " + err;
  }
}
'@
$ctrlFile = Join-Path $Work 'ctrlc.cs'
[System.IO.File]::WriteAllText($ctrlFile, $ctrlSource, $utf8)

function Send-CtrlC([int]$ProcessId) {
  if (-not $IsWindows) { & kill -INT $ProcessId; return 'sent' }
  $command = "Add-Type -TypeDefinition (Get-Content -Raw -LiteralPath '$ctrlFile'); [CtrlC]::Send($ProcessId)"
  $text = & pwsh -NoProfile -NonInteractive -Command $command 2>&1 | Out-String
  $text.Trim()
}

function Start-Hidden([string[]]$NodeArgs, [string]$Stdout, [string]$Stderr, [hashtable]$Env = @{}) {
  $saved = @{}
  foreach ($key in $Env.Keys) { $saved[$key] = [Environment]::GetEnvironmentVariable($key); [Environment]::SetEnvironmentVariable($key, $Env[$key]) }
  try {
    $quoted = ($NodeArgs | ForEach-Object { if ($_ -match '[\s"]') { '"' + $_ + '"' } else { $_ } }) -join ' '
    $hidden = if ($IsWindows) { @{ WindowStyle = 'Hidden' } } else { @{} }
    Start-Process -FilePath node -ArgumentList $quoted @hidden -PassThru -RedirectStandardOutput $Stdout -RedirectStandardError $Stderr
  } finally {
    foreach ($key in $saved.Keys) { [Environment]::SetEnvironmentVariable($key, $saved[$key]) }
  }
}

$ctrlCReachesNode = $null
function Test-CtrlCDelivery {
  if ($null -ne $script:ctrlCReachesNode) { return $script:ctrlCReachesNode }
  $probe = Join-Path $Work 'probe-sigint.mjs'
  [System.IO.File]::WriteAllText($probe, "process.on('SIGINT', () => process.exit(7));`nsetInterval(() => {}, 1000);`n", $utf8)
  $p = Start-Hidden @($probe) (Join-Path $Work 'probe.out') (Join-Path $Work 'probe.err')
  Start-Sleep -Seconds 2
  $sent = Send-CtrlC $p.Id
  $exited = $p.WaitForExit(10000)
  $code = if ($exited) { $p.ExitCode } else { 'running' }
  if (-not $exited) { Stop-Process -Id $p.Id -Force }
  $script:ctrlCReachesNode = [pscustomobject]@{ Works = ($exited -and $code -eq 7); Detail = "helper: $sent; probe node exit: $code" }
  $script:ctrlCReachesNode
}

function Test-Termination([string]$How) {
  $base = Join-Path $Work "slow-$How"
  $tmp = Join-Path $base 'temp'
  $out = Join-Path $base 'out'
  New-Item -ItemType Directory -Force $tmp | Out-Null
  [System.IO.File]::WriteAllText((Join-Path $base 'Slow.tla'), "---- MODULE Slow ----`r`nEXTENDS Naturals`r`nVARIABLE n`r`nInit == n = 0`r`nNext == n' = n + 1`r`n====`r`n", $utf8)
  [System.IO.File]::WriteAllText((Join-Path $base 'Slow.cfg'), "INIT Init`r`nNEXT Next`r`n", $utf8)
  $stdout = Join-Path $base 'stdout.txt'
  $stderr = Join-Path $base 'stderr.txt'
  $defaultTemp = [System.IO.Path]::GetTempPath()
  $before = @(Get-ChildItem $defaultTemp -Filter 'statechart-*' -Force -ErrorAction SilentlyContinue).Count

  $node = Start-Hidden @('--disable-warning=ExperimentalWarning', $entry, (Join-Path $base 'Slow.tla'), '--out', $out) $stdout $stderr @{ TEMP = $tmp; TMP = $tmp; TMPDIR = $(if ($IsWindows) { $null } else { $tmp }) }
  try {
    $up = Wait-Until { -not $node.HasExited -and [bool](Get-RunProcs $base | Where-Object { $_.Name -eq 'java' -and $_.Command -like '*tlc2.TLC*' }) } 90
    $stderrText = if (Test-Path $stderr) { Read-Text $stderr } else { '' }
    Assert $up "TLC did not start. stderr: $(Short $stderrText)"
    Start-Sleep -Seconds 3
    $snapshot = @(Get-RunProcs $base)
    $tlc = $snapshot | Where-Object { $_.Name -eq 'java' -and $_.Command -like '*tlc2.TLC*' } | Select-Object -First 1
    Assert ($tlc.Command -like "*-Djava.io.tmpdir=$tmp*") "TLC java.io.tmpdir is not under the redirected TEMP ($tmp): $(Short $tlc.Command 200)"
    $redirected = @(Get-ChildItem $tmp -Force).Count
    Assert ($redirected -gt 0) 'the run did not create its scratch folder under the redirected TEMP'

    $limitation = $null
    if ($How -eq 'ctrl-c') {
      $delivery = Test-CtrlCDelivery
      if (-not $delivery.Works) {
        $limitation = "a real Ctrl+C cannot be delivered on this runner ($($delivery.Detail))"
      } else {
        $sent = Send-CtrlC $node.Id
        Assert ($sent -eq 'sent') "Ctrl+C was not sent: $sent"
        Assert ($node.WaitForExit(30000)) 'statechart did not exit within 30 s of Ctrl+C'
        $stderrText = Read-Text $stderr
        Assert ($node.ExitCode -eq 130) "exit code after Ctrl+C was $($node.ExitCode), not 130. stderr: $(Short $stderrText)"
        Assert ($stderrText -match 'SIGINT stopped the check') "stderr lacks the SIGINT message: $(Short $stderrText)"
      }
    } else {
      Stop-Process -Id $node.Id -Force
      Assert ($node.WaitForExit(30000)) 'the parent did not end after Stop-Process'
    }
    if ($limitation) { Stop-Process -Id $node.Id -Force -ErrorAction SilentlyContinue }

    $gone = Wait-Until { -not (Get-RunProcs $base | Where-Object { $_.Name -in 'node', 'java' }) } 30
    $left = @(Get-RunProcs $base | Where-Object { $_.Name -in 'node', 'java' })
    $cleaned = Wait-Until { @(Get-ChildItem $tmp -Force).Count -eq 0 } 20
    $stage = @(Get-ChildItem $base -Force -Filter '.out.statechart-*')
    $after = @(Get-ChildItem $defaultTemp -Filter 'statechart-*' -Force -ErrorAction SilentlyContinue).Count
    $facts = "snapshot before stop: $(Describe-Procs $snapshot); after: $(Describe-Procs $left); redirected temp entries: $redirected -> $(@(Get-ChildItem $tmp -Force).Count); stage folders left: $($stage.Count); out exists: $(Test-Path $out); statechart-* in the default temp: $before -> $after"
    Assert $gone "processes of the run survived: $(Describe-Procs $left); $facts"
    Assert $cleaned "the scratch folder under TEMP was not cleaned; $facts"
    Assert ($stage.Count -eq 0) "the stage folder was left behind; $facts"
    Assert (-not (Test-Path $out)) "the output folder exists after the stop; $facts"
    Assert ($after -le $before) "statechart-* folders were created in the default temp, so TEMP was not honored; $facts"
    if ($limitation) { return [pscustomobject]@{ Status = 'not testable'; Evidence = "$limitation. Parent was ended with Stop-Process instead; $facts" } }
    if ($How -eq 'ctrl-c') { return "Ctrl+C reached the parent: exit 130, 'SIGINT stopped the check'. $facts" }
    return "parent ended with Stop-Process (TerminateProcess), so only the janitor could clean. $facts"
  } finally {
    if (-not $node.HasExited) { Stop-Process -Id $node.Id -Force -ErrorAction SilentlyContinue }
    foreach ($proc in Get-RunProcs $base) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
  }
}

# ---- header ----
$nodeVersion = (& node --version).Trim()
$javaVersion = if (Get-Command java -ErrorAction SilentlyContinue) { ((& java -version 2>&1 | Select-Object -First 1) | Out-String).Trim() } else { 'java not on PATH' }
$firstRuleTla = Join-Path $corpus 'FirstRule/FirstRule.tla'
$crlf = ([System.IO.File]::ReadAllBytes($firstRuleTla) -contains 13)
$header = "node $nodeVersion; $javaVersion; $([System.Runtime.InteropServices.RuntimeInformation]::OSDescription); checked-out FirstRule.tla has CR bytes: $crlf; mode: $Mode"
Write-Host $header

if ($Mode -eq 'tla') {
  Assert ([bool]$env:TLA2TOOLS) 'TLA2TOOLS is not set'

  Check 'TLA+ spec that passes (Login with --view)' {
    $dir = Join-Path $Work 'login'
    Copy-Case 'Login' $dir
    $r = Invoke-Statechart @((Join-Path $dir 'Login.tla'), '--view', (Join-Path $dir 'view.mjs'), '--out', (Join-Path $dir 'out'))
    Assert ($r.Code -eq 0) "exit $($r.Code), stderr: $(Short $r.Err)"
    Assert-Same (Join-Path $dir 'out/chart.mmd') (Join-Path $corpus 'Login/chart.mmd') 'chart.mmd'
    Assert-Same (Join-Path $dir 'out/report.md') (Join-Path $corpus 'Login/report.md') 'report.md'
    "exit 0 in $($r.Seconds) s; chart.mmd and report.md match the committed ones; files: $((Get-ChildItem (Join-Path $dir 'out') -Name) -join ', ')"
  }

  Check 'TLA+ spec that fails a rule (FirstRule)' {
    $dir = Join-Path $Work 'firstrule'
    Copy-Case 'FirstRule' $dir
    $r = Invoke-Statechart @((Join-Path $dir 'FirstRule.tla'), '--out', (Join-Path $dir 'out'))
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err)"
    Assert ($r.Out -match '## NotOne breaks') 'stdout lacks the NotOne verdict'
    Assert ($r.Out -match 'Wrote ') 'stdout lacks the Wrote line'
    Assert-Same (Join-Path $dir 'out/chart.mmd') (Join-Path $corpus 'FirstRule/chart.mmd') 'chart.mmd'
    Assert-Same (Join-Path $dir 'out/report.md') (Join-Path $corpus 'FirstRule/report.md') 'report.md'
    "exit 1 in $($r.Seconds) s; stdout carries '## NotOne breaks'; chart.mmd and report.md match the committed ones"
  }

  $spaced = Join-Path $Work 'path with spaces & ü é/spec dir'
  Check 'spec path with spaces and Latin letters outside ASCII (ü é), output folder in Hangul' {
    Copy-Case 'FirstRule' $spaced
    $out = Join-Path $spaced '결과 output'
    $r = Invoke-Statechart @((Join-Path $spaced 'FirstRule.tla'), '--out', $out)
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err)"
    Assert-Same (Join-Path $out 'chart.mmd') (Join-Path $corpus 'FirstRule/chart.mmd') 'chart.mmd'
    Assert-Same (Join-Path $out 'report.md') (Join-Path $corpus 'FirstRule/report.md') 'report.md'
    Assert ($r.Out -match [regex]::Escape('Wrote ' + $out)) "stdout does not name the output folder: $(Short $r.Out 200)"
    "spec and --out under '$spaced': exit 1, chart.mmd and report.md match the committed ones, 'Wrote' names the Hangul output folder"
  }

  Check 'CRLF spec, config and view as git on Windows checks them out' {
    $notes = @()
    foreach ($name in 'FirstRule', 'Login') {
      $dir = Join-Path $Work "crlf-$name"
      Copy-Case $name $dir
      foreach ($file in Get-ChildItem $dir -File) {
        [System.IO.File]::WriteAllText($file.FullName, ((Read-Text $file.FullName) -replace "`r?`n", "`r`n"), $utf8)
      }
      Assert ([System.IO.File]::ReadAllBytes((Join-Path $dir "$name.tla")) -contains 13) "$name.tla has no CR bytes after conversion"
      $viewFile = Join-Path $dir 'view.mjs'
      $arguments = @((Join-Path $dir "$name.tla"))
      if (Test-Path $viewFile) { $arguments += @('--view', $viewFile) }
      $arguments += @('--out', (Join-Path $dir 'out'))
      $r = Invoke-Statechart $arguments
      $want = if ($name -eq 'FirstRule') { 1 } else { 0 }
      Assert ($r.Code -eq $want) "$name with CRLF files: exit $($r.Code), want $want, stderr: $(Short $r.Err)"
      Assert-Same (Join-Path $dir 'out/chart.mmd') (Join-Path $corpus "$name/chart.mmd") "$name chart.mmd"
      Assert-Same (Join-Path $dir 'out/report.md') (Join-Path $corpus "$name/report.md") "$name report.md"
      $notes += "$name exit $want"
    }
    "all input files converted to CRLF; $($notes -join ', '); chart.mmd and report.md match the LF ones"
  }

  Check 'spec folder with characters outside the ANSI code page (Hangul on this Western Windows)' {
    $hangul = Join-Path $Work '경로 한글/spec dir'
    Copy-Case 'FirstRule' $hangul
    $out = Join-Path $hangul 'out'
    $r = Invoke-Statechart @((Join-Path $hangul 'FirstRule.tla'), '--out', $out)
    $same = (Test-Path (Join-Path $out 'chart.mmd')) -and ((Norm (Read-Text (Join-Path $out 'chart.mmd'))) -ceq (Norm (Read-Text (Join-Path $corpus 'FirstRule/chart.mmd'))))
    if ($r.Code -eq 1 -and $same) { return "exit 1, chart.mmd matches the committed one; the spec folder name reached TLC through the working directory" }
    throw "exit $($r.Code): $(Short $r.Err 500)"
  }

  Check 'TEMP and TMP in a Hangul folder (profile with a non-ANSI name), and Hangul in TLC output through the encoding flags' {
    $dir = Join-Path $Work '임시 한글'
    Copy-Case 'FirstRule' $dir
    $hangulTemp = Join-Path $dir 'temp 한글'
    New-Item -ItemType Directory $hangulTemp | Out-Null
    $out = Join-Path $dir 'out'
    $r = Invoke-Statechart @((Join-Path $dir 'FirstRule.tla'), '--out', $out) @{ TEMP = $hangulTemp; TMP = $hangulTemp; TMPDIR = $(if ($IsWindows) { $null } else { $hangulTemp }) }
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err 500)"
    Assert-Same (Join-Path $out 'chart.mmd') (Join-Path $corpus 'FirstRule/chart.mmd') 'chart.mmd'
    $left = @(Get-ChildItem $hangulTemp -Force)
    Assert ($left.Count -eq 0) "left in the Hangul TEMP: $($left.Name -join ', ')"
    $text = Read-Text (Join-Path $out 'tlc.out')
    $line = ($text -split "`r?`n" | Where-Object { $_ -like 'Parsing file*FirstRule.tla' } | Select-Object -First 1)
    Assert ($line) 'tlc.out has no Parsing file line for the spec'
    Assert (-not $IsWindows -or $line.Contains('temp 한글')) "the Hangul TEMP folder name is garbled in tlc.out (the JVM stdout encoding): $line"
    Assert (-not $text.Contains([string][char]0xFFFD)) 'tlc.out has U+FFFD replacement characters'
    "exit 1 with TEMP, TMP and the spec folder all in Hangul; chart.mmd matches; the TEMP folder is empty afterwards; TLC's own output names the Hangul folder intact: $line"
  }

  Check 'diagnostic: how the JVM receives a Hangul path as an argument, as the working directory, in an argfile' {
    $echoDir = Join-Path $Work 'echo'
    New-Item -ItemType Directory -Force $echoDir | Out-Null
    $src = Join-Path $echoDir 'Echo.java'
    [System.IO.File]::WriteAllText($src, @'
public class Echo {
  static String hex(String s) { StringBuilder b = new StringBuilder(); s.codePoints().limit(160).forEach(c -> b.append(String.format("%X ", c))); return b.toString().trim(); }
  public static void main(String[] a) {
    for (int i = 0; i < a.length; i++) System.out.println("arg" + i + " " + hex(a[i]) + " exists=" + new java.io.File(a[i]).exists());
    System.out.println("user.dir " + hex(System.getProperty("user.dir")));
    System.out.println("jnu=" + System.getProperty("sun.jnu.encoding") + " native=" + System.getProperty("native.encoding") + " stdout=" + System.getProperty("stdout.encoding"));
  }
}
'@, $utf8)
    $dir = Join-Path $Work '경로 한글'
    function Run-Java([string[]]$JavaArgs, [string]$Cwd) {
      $psi = [System.Diagnostics.ProcessStartInfo]::new('java')
      foreach ($a in $JavaArgs) { $psi.ArgumentList.Add($a) }
      $psi.WorkingDirectory = $Cwd
      $psi.RedirectStandardOutput = $true
      $psi.RedirectStandardError = $true
      $psi.StandardOutputEncoding = $utf8
      $p = [System.Diagnostics.Process]::Start($psi)
      $o = $p.StandardOutput.ReadToEnd() + $p.StandardError.ReadToEnd()
      $p.WaitForExit()
      ($o -split "`r?`n" | Where-Object { $_ }) -join ' / '
    }
    $argfile = Join-Path $echoDir 'args.txt'
    $esc = { param($x) '"' + ($x -replace '\\', '\\') + '"' }
    [System.IO.File]::WriteAllText($argfile, ((@('-Dstdout.encoding=UTF-8', (& $esc $src), (& $esc $dir))) -join "`n"), $utf8)
    $parts = @(
      "Hangul is C548 AE00, a question mark is 3F.",
      "ABSOLUTE ARG: $(Run-Java @('-Dstdout.encoding=UTF-8', $src, $dir) $echoDir)",
      "CWD AND DOT: $(Run-Java @('-Dstdout.encoding=UTF-8', $src, '.') $dir)",
      "ARGFILE: $(Run-Java @("@$argfile") $echoDir)"
    )
    $parts -join ' || '
  }

  Check 'SANY error location with a CRLF spec in a path with ü é' {
    $bad = Join-Path $spaced 'Bad.tla'
    [System.IO.File]::WriteAllText($bad, "---- MODULE Bad ----`r`nVARIABLE x`r`nInit == x = `r`n====`r`n", $utf8)
    [System.IO.File]::WriteAllText((Join-Path $spaced 'Bad.cfg'), "INIT Init`r`nNEXT Init`r`n", $utf8)
    $r = Invoke-Statechart @($bad, '--out', (Join-Path $spaced 'bad-out'))
    Assert ($r.Code -eq 2) "exit $($r.Code), stderr: $(Short $r.Err)"
    Assert ($r.Err -match 'line \d+, column \d+') "stderr lacks the line and column: $(Short $r.Err)"
    Assert ($r.Err.Contains('path with spaces & ü é')) "stderr garbles the non-ASCII path: $(Short $r.Err)"
    Assert (-not (Test-Path (Join-Path $spaced 'bad-out'))) 'a failed run created the output folder'
    "exit 2; stderr: $(Short ($r.Err -split "`n" | Select-String 'line \d+, column \d+' | Select-Object -First 1))"
  }

  Check 'existing empty --out folder is reused, a non-empty one is refused' {
    $dir = Join-Path $Work 'emptyout'
    Copy-Case 'FirstRule' $dir
    $out = Join-Path $dir 'out'
    New-Item -ItemType Directory $out | Out-Null
    $r = Invoke-Statechart @((Join-Path $dir 'FirstRule.tla'), '--out', $out)
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err)"
    $files = (Get-ChildItem $out -Name | Sort-Object) -join ', '
    Assert ($files -eq 'chart.mmd, report.md, tlc.out') "unexpected files in the reused folder: $files"
    Assert-Same (Join-Path $out 'chart.mmd') (Join-Path $corpus 'FirstRule/chart.mmd') 'chart.mmd'
    $again = Invoke-Statechart @((Join-Path $dir 'FirstRule.tla'), '--out', $out)
    Assert ($again.Code -eq 2) "second run exit $($again.Code), not 2"
    Assert ($again.Err -match 'is not empty') "second run stderr: $(Short $again.Err)"
    Assert (((Get-ChildItem $out -Name | Sort-Object) -join ', ') -eq $files) 'the non-empty folder changed'
    "empty folder: exit 1 and files $files; second run on the same folder: exit 2 'is not empty', folder unchanged"
  }

  Check 'TEMP and TMP redirect leaves nothing behind after a normal run' {
    $dir = Join-Path $Work 'redirect'
    Copy-Case 'FirstRule' $dir
    $redirect = Join-Path $dir 'redirected temp'
    New-Item -ItemType Directory $redirect | Out-Null
    $defaultTemp = [System.IO.Path]::GetTempPath()
    $before = @(Get-ChildItem $defaultTemp -Filter 'statechart-*' -Force -ErrorAction SilentlyContinue).Count
    $r = Invoke-Statechart @((Join-Path $dir 'FirstRule.tla'), '--out', (Join-Path $dir 'out')) @{ TEMP = $redirect; TMP = $redirect; TMPDIR = $null }
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err)"
    $left = @(Get-ChildItem $redirect -Force)
    $after = @(Get-ChildItem $defaultTemp -Filter 'statechart-*' -Force -ErrorAction SilentlyContinue).Count
    Assert ($left.Count -eq 0) "left in the redirected TEMP: $($left.Name -join ', ')"
    Assert ($after -le $before) "statechart-* in the default temp: $before -> $after"
    "exit 1; redirected TEMP empty afterwards; statechart-* folders in the default temp: $before -> $after"
  }

  Check 'every corpus spec, run live through the launcher, matches its committed chart and report' {
    $mismatch = @()
    $count = 0
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    foreach ($case in Get-ChildItem $corpus -Directory | Sort-Object Name) {
      $name = $case.Name
      $dir = Join-Path $Work "corpus/$name"
      Copy-Case $name $dir
      $viewFile = Join-Path $dir 'view.mjs'
      $arguments = @((Join-Path $dir "$name.tla"))
      if (Test-Path $viewFile) { $arguments += @('--view', $viewFile) }
      $arguments += @('--out', (Join-Path $dir 'out'))
      $r = Invoke-Statechart $arguments
      $first = Join-Path $case.FullName 'verdict-1.exit'
      $plain = if (Test-Path $first) { [int](Read-Text $first).Trim() } else { 0 }
      $want = if ($plain -eq 0) { 0 } elseif ($plain -in 11, 12, 13) { 1 } else { 2 }
      $count++
      if ($r.Code -ne $want) { $mismatch += "$name exit $($r.Code) want $want"; continue }
      foreach ($file in 'report.md', 'chart.mmd') {
        $expected = Join-Path $case.FullName $file
        $actual = Join-Path $dir "out/$file"
        if (-not (Test-Path $expected)) { continue }
        if (-not (Test-Path $actual)) { $mismatch += "$name lacks $file"; continue }
        if ((Norm (Read-Text $actual)) -cne (Norm (Read-Text $expected))) { $mismatch += "$name $file differs" }
      }
    }
    Assert ($mismatch.Count -eq 0) "$($mismatch.Count) of $count differ: $($mismatch -join '; ')"
    "$count corpus specs, exit code, report.md and chart.mmd all match, in $([math]::Round($clock.Elapsed.TotalSeconds)) s"
  }

  Check 'interrupt with a real Ctrl+C stops the whole process tree' { Test-Termination 'ctrl-c' }
  Check 'forced exit of the parent: the janitor stops the tree and cleans' { Test-Termination 'forced' }
}

if ($Mode -eq 'mise') {
  Assert (-not $env:TLA2TOOLS) 'TLA2TOOLS must be unset for the mise first run'
  Check 'first run installs Java and TLC through mise (no TLA2TOOLS)' {
    $dir = Join-Path $Work 'misefirst'
    Copy-Case 'FirstRule' $dir
    $r = Invoke-Statechart @((Join-Path $dir 'FirstRule.tla'), '--out', (Join-Path $dir 'out')) @{ TLA2TOOLS = $null; JAVA = $null } -TimeoutSec 900
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err)"
    Assert-Same (Join-Path $dir 'out/chart.mmd') (Join-Path $corpus 'FirstRule/chart.mmd') 'chart.mmd'
    Assert-Same (Join-Path $dir 'out/report.md') (Join-Path $corpus 'FirstRule/report.md') 'report.md'
    $running = (Read-Text (Join-Path $dir 'out/tlc.out') -split "`r?`n" | Where-Object { $_ -like '*worker*' } | Select-Object -First 1)
    "exit 1 in $($r.Seconds) s with TLA2TOOLS and JAVA unset; chart.mmd and report.md match the committed ones; TLC reports: $running"
  }
  Check 'second run finds the installed tools without installing' {
    $dir = Join-Path $Work 'misesecond'
    Copy-Case 'FirstRule' $dir
    $r = Invoke-Statechart @((Join-Path $dir 'FirstRule.tla'), '--out', (Join-Path $dir 'out')) @{ TLA2TOOLS = $null; JAVA = $null } -TimeoutSec 300
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err)"
    "exit 1 in $($r.Seconds) s"
  }
}

if ($Mode -eq 'lean') {
  Assert ([bool]$env:LEAN_SYSROOT) 'LEAN_SYSROOT is not set'
  $leanDir = Join-Path $Work '리안 with spaces & ü'
  New-Item -ItemType Directory -Force $leanDir | Out-Null
  Check 'Lean proof that is clean (LEAN_SYSROOT, non-ASCII path)' {
    $file = Join-Path $leanDir 'Clean.lean'
    [System.IO.File]::WriteAllText($file, "theorem clean : True := by trivial`n", $utf8)
    $out = Join-Path $leanDir 'clean out'
    $r = Invoke-Statechart @($file, 'clean', '--out', $out) @{} -TimeoutSec 300
    Assert ($r.Code -eq 0) "exit $($r.Code), stderr: $(Short $r.Err)"
    $files = (Get-ChildItem $out -Name | Sort-Object) -join ', '
    Assert ((Get-ChildItem $out -Name) -contains 'lemmas.mmd') "no lemmas.mmd; files: $files"
    "exit 0 in $($r.Seconds) s; files: $files"
  }
  Check 'Lean proof with a sorry gives audit exit 1' {
    $file = Join-Path $leanDir 'Gap.lean'
    [System.IO.File]::WriteAllText($file, "theorem gap : 1 = 1 := by sorry`n", $utf8)
    $out = Join-Path $leanDir 'gap out'
    $r = Invoke-Statechart @($file, 'gap', '--out', $out) @{} -TimeoutSec 300
    Assert ($r.Code -eq 1) "exit $($r.Code), stderr: $(Short $r.Err)"
    Assert ((Read-Text (Join-Path $out 'report.md')) -match 'sorry') 'report.md does not mention sorry'
    "exit 1 in $($r.Seconds) s; report.md mentions sorry"
  }
}

# ---- summary ----
$failed = @($results | Where-Object Status -eq 'fail')
$lines = @("### Windows end-to-end checks ($Mode)", '', $header, '', '| Check | Result | Evidence |', '| --- | --- | --- |')
foreach ($r in $results) {
  $evidence = (Short $r.Evidence 700) -replace '\|', '\|'
  $lines += "| $($r.Name) | $($r.Status) | $evidence |"
}
$text = ($lines -join "`n") + "`n"
Write-Host $text
if ($SummaryPath) { [System.IO.File]::AppendAllText($SummaryPath, "`n$text", $utf8) }
if ($failed.Count) { Write-Host "::error::$($failed.Count) Windows check(s) failed"; exit 1 }
