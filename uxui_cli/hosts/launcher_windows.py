"""Story 8.6 (FR-28, AD-2): `bin/uxui.cmd` of the Claude Code plugin for Windows.

`cmd.exe` cannot resolve links, so the `.cmd` asks Windows PowerShell (present on every supported Windows) to walk
`CLI_RESOLUTION_ORDER` with the same rules as the POSIX launcher and print the real path it chose; the `.cmd` then
starts that file with the original arguments. The script sits in the `.cmd` itself after `exit /b` (cmd.exe never
reads that far); PowerShell reads the file and runs the text after `PS_BEGIN`, so no quoting of the script meets
`cmd.exe` and the command line stays short. Nothing found: PowerShell prints `CLI_NOT_RESOLVABLE` on stderr and the
`.cmd` exits with `LAUNCHER_EXIT`.
"""
from __future__ import annotations

from .cli_resolution import (CLI_RESOLUTION_ORDER, STEP_ENV, STEP_PATH, STEP_USER_BIN, USER_BIN_PARTS, UXUI_BIN_ENV,
                             WINDOWS_CLI_FILE, WINDOWS_PATH_NAMES, cli_resolution_text)
from .launcher_text import LAUNCHER_EXIT, LAUNCHER_MARK, LAUNCHER_MARK_SCAN_BYTES, not_resolvable_message

# PowerShell expressions yielding each step's candidates, keyed by step.
_STEP_CANDIDATES = {
    STEP_ENV: f"if($env:{UXUI_BIN_ENV}){{,$env:{UXUI_BIN_ENV}}}else{{@()}}",
    STEP_PATH: "@(foreach($d in ($env:PATH -split ';')){if(-not $d){$d='.'};foreach($n in @("
               + ",".join(f"'{n}'" for n in WINDOWS_PATH_NAMES) + ")){Join-Path $d $n}})",
    STEP_USER_BIN: "if($env:USERPROFILE){,(Join-Path $env:USERPROFILE '" + "\\".join((*USER_BIN_PARTS, WINDOWS_CLI_FILE))
                   + "')}else{@()}",
}

_SCRIPT = r"""$ErrorActionPreference='Stop'
Get-ChildItem env: | Where-Object { $_.Name -like 'GIT_*' } | ForEach-Object { Remove-Item -LiteralPath ("env:" + $_.Name) }
function Real([string]$p){
 try{$full=[IO.Path]::GetFullPath($p)}catch{return $null}
 if($full.StartsWith('\\')){return $null}
 for($n=0;$n -lt 64;$n++){
  $parts=$full.Split('\');$cur=$parts[0]+'\';$changed=$false
  for($i=1;$i -lt $parts.Length;$i++){
   if($parts[$i] -eq ''){continue}
   $next=Join-Path $cur $parts[$i]
   $item=Get-Item -LiteralPath $next -Force -ErrorAction SilentlyContinue
   if($null -eq $item){return $null}
   if($item.LinkType -and $item.Target){
    $t=@($item.Target)[0]
    if(-not [IO.Path]::IsPathRooted($t)){$t=Join-Path $cur $t}
    if($i -lt $parts.Length-1){$t=$t+'\'+($parts[($i+1)..($parts.Length-1)] -join '\')}
    $full=[IO.Path]::GetFullPath($t);$changed=$true;break
   }
   $cur=$next
  }
  if(-not $changed){return $full.TrimEnd('\')}
 }
 return $null
}
function Under([string]$p,[string]$r){$r=$r.TrimEnd('\');return ($p -ieq $r) -or $p.StartsWith($r+'\',[StringComparison]::OrdinalIgnoreCase)}
function G([string[]]$a){try{$o=& git @a 2>$null}catch{return $null};if($LASTEXITCODE -ne 0){return $null};return ,@($o)}
function GIn([string]$i,[string[]]$a){try{$o=$i | & git @a 2>$null}catch{return $null};if($LASTEXITCODE -ne 0){return $null};return ,@($o)}
$roots=@();$gits=@()
function AddRoots([string]$s){
 if(-not $s -or -not (Test-Path -LiteralPath $s -PathType Container)){return}
 $d=Real $s;if(-not $d){return};$p=$d
 while($true){
  if((Test-Path -LiteralPath (Join-Path $p 'design.config.json')) -or (Test-Path -LiteralPath (Join-Path $p '.uxui\lock.json')) -or (Test-Path -LiteralPath (Join-Path $p '.git'))){break}
  $up=Split-Path -Parent $p;if(-not $up){$p=$d;break};$p=$up
 }
 $global:roots+=$p;$m=$p
 while($m){
  if(Test-Path -LiteralPath (Join-Path $m '.git')){
   $global:roots+=$m;$top=G @('-C',$p,'rev-parse','--show-toplevel')
   if($top -and $top[0]){$t=Real ($top[0] -replace '/','\');if($t){$global:roots+=$t;$global:gits+=$t}}
   break
  }
  $m=Split-Path -Parent $m
 }
}
AddRoots (Get-Location).ProviderPath
AddRoots $env:CLAUDE_PROJECT_DIR
function IgnoredOk([string]$g,[string]$r){
 $rel=$r.Substring($g.TrimEnd('\').Length+1);$dirs=Split-Path -Parent $rel;if(-not $dirs){return $false}
 $acc=''
 foreach($part in $dirs.Split('\')){
  if($acc){$acc=$acc+'/'+$part}else{$acc=$part}
  $o=GIn ($acc+'/'+[char]0) @('-C',$g,'check-ignore','-v','-z','--stdin')
  if(-not $o){continue}
  $f=($o -join "`n").Split([char]0)
  if($f.Length -lt 4 -or -not $f[0]){continue}
  if($f[2].StartsWith('!')){continue}
  if((Split-Path -Leaf $f[0]) -ne '.gitignore'){return $false}
  $ts=G @('-C',$g,'--literal-pathspecs','ls-files','--cached','--',$f[0]);if(-not $ts -or -not ($ts -join '')){return $false}
  $tr=G @('-C',$g,'--literal-pathspecs','ls-files','--cached','--',($acc+'/'));if($null -eq $tr){return $false}
  return -not ($tr -join '')
 }
 return $false
}
function Allowed([string]$r){
 $in=$false;foreach($x in $roots){if(Under $r $x){$in=$true}}
 if(-not $in){return $true}
 foreach($g in $gits){if((Under $r $g) -and (IgnoredOk $g $r)){return $true}}
 return $false
}
$self=Real $env:UXUI_LAUNCHER_SELF
function TryCli([string]$c){
 if(-not (Test-Path -LiteralPath $c -PathType Leaf)){return $null}
 $r=Real $c;if(-not $r -or -not (Test-Path -LiteralPath $r -PathType Leaf)){return $null}
 if($self -and ($r -ieq $self)){return $null}
 $fs=[IO.File]::OpenRead($r);$b=New-Object byte[] @SCAN@;$k=$fs.Read($b,0,@SCAN@);$fs.Close()
 if([Text.Encoding]::ASCII.GetString($b,0,$k).Contains('@MARK@')){return $null}
 if(-not (Allowed $r)){[Console]::Error.WriteLine("uxui launcher: skipped $c (real path $r): inside the project or its git root (CLI_NOT_RESOLVABLE inside-project)");return $null}
 return $r
}
@STEPS@
[Console]::Error.WriteLine('@MESSAGE@')
"""


def render_powershell_script() -> str:
    """The PowerShell part of the `.cmd`."""
    steps = "\n".join(f"foreach($c in ({_STEP_CANDIDATES[s.step]})){{$r=TryCli $c;if($r){{Write-Output $r;exit 0}}}}"
                      for s in CLI_RESOLUTION_ORDER)
    return (_SCRIPT.replace("@MARK@", LAUNCHER_MARK).replace("@STEPS@", steps)
            .replace("@SCAN@", str(LAUNCHER_MARK_SCAN_BYTES))
            .replace("@MESSAGE@", not_resolvable_message().replace("'", "''")))


# Line that starts the PowerShell part of the `.cmd` (a PowerShell block comment). The command line spells it in two
# halves so the search finds this line, not the command line itself.
PS_BEGIN = "<#PSBEGIN#>"
_PS_BEGIN_SPLIT = "'<#PS'+'BEGIN#>'"
# Windows PowerShell by absolute path (review fix): cmd.exe looks in the current directory before PATH, so a bare
# `powershell` could start a `powershell.bat` planted in the repo.
PS_EXE = r"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
# `for /f` runs its command through `cmd /c`, which strips the first and the last quote: the outer pair is for it.
_PS_RUN = ('""%UXUI_PS%" -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command '
           f'"$s=[IO.File]::ReadAllText($env:UXUI_LAUNCHER_SELF);iex $s.Substring($s.IndexOf({_PS_BEGIN_SPLIT}))""')
_SKIP = "uxui launcher: CLI_NOT_RESOLVABLE:"


def render_cmd_launcher(marker_line: str) -> str:
    """Text of `bin/uxui.cmd`. LF line ends: `.gitattributes` stores every text file with LF, and a script without
    labels runs the same under `cmd.exe` with LF."""
    lines = [
        "@echo off",
        marker_line,
        f"REM uxui launcher of the UXUI Engineering Claude Code plugin ({LAUNCHER_MARK}). Story 8.6 (FR-28, AD-2).",
        f"REM Resolution order: {cli_resolution_text().replace('%', '%%')}.",
        "REM The order and the location rules run in Windows PowerShell: the script after the PSBEGIN line below.",
        "setlocal",
        # No command of this script (nor of the `cmd /c` of `for /f`) is looked up in the current directory.
        'set "NoDefaultCurrentDirectoryInExePath=1"',
        'set "UXUI_LAUNCHER_SELF=%~f0"',
        'set "UXUI_RESOLVED="',
        f'set "UXUI_PS={PS_EXE}"',
        f'if not exist "%UXUI_PS%" (echo {_SKIP} Windows PowerShell not found at "%UXUI_PS%" 1>&2& exit /b {LAUNCHER_EXIT})',
        f'for /f "usebackq delims=" %%P in (`{_PS_RUN}`) do set "UXUI_RESOLVED=%%P"',
        f"if not defined UXUI_RESOLVED exit /b {LAUNCHER_EXIT}",
        # PowerShell already applied the location rule; the `.cmd` still starts only an existing absolute drive
        # path that is not under the current directory.
        f'if not "%UXUI_RESOLVED:~1,2%"==":\\" (echo {_SKIP} "%UXUI_RESOLVED%" is not an absolute path 1>&2& exit /b {LAUNCHER_EXIT})',
        f'if not exist "%UXUI_RESOLVED%" (echo {_SKIP} "%UXUI_RESOLVED%" does not exist 1>&2& exit /b {LAUNCHER_EXIT})',
        'call set "UXUI_REST=%%UXUI_RESOLVED:%CD%\\=%%"',
        f'if /i not "%UXUI_REST%"=="%UXUI_RESOLVED%" (echo {_SKIP} "%UXUI_RESOLVED%" lies inside the current directory 1>&2& exit /b {LAUNCHER_EXIT})',
        '"%UXUI_RESOLVED%" %*',
        "exit /b %ERRORLEVEL%",
        PS_BEGIN,
    ]
    return "\n".join(lines) + "\n" + render_powershell_script()
