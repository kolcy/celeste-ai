param(
    [Parameter(Mandatory = $true, Position = 0)][string]$Type,
    [Parameter(Position = 1)][string]$Filter = "",
    [string]$CelesteDir = "D:\steam\steamapps\common\Celeste"
)

# Usage:
#   .\members.ps1 Player
#   .\members.ps1 Player Ground
#   .\members.ps1 Celeste.Player Dash
#
# Dumps public members of a type in Celeste.dll.
# Does not depend on IDE indexing, so it always works.

$ErrorActionPreference = "Stop"

Add-Type -Path (Join-Path $CelesteDir 'Mono.Cecil.dll')
$asm = [Mono.Cecil.AssemblyDefinition]::ReadAssembly((Join-Path $CelesteDir 'Celeste.dll'))

function Get-TypeName($t) {
    if ($null -eq $t) { return "?" }
    if ($t -is [Mono.Cecil.GenericInstanceType]) {
        $inner = ($t.GenericArguments | ForEach-Object { Get-TypeName $_ }) -join ', '
        return $t.ElementType.Name + '<' + $inner + '>'
    }
    return $t.Name
}

$t = $asm.MainModule.GetType($Type)
if (-not $t) { $t = $asm.MainModule.GetType("Celeste.$Type") }
if (-not $t) {
    $hits = $asm.MainModule.Types | Where-Object { $_.Name -like "*$Type*" } | Select-Object -First 15
    if ($hits) {
        Write-Output "Type '$Type' not found. Did you mean:"
        $hits | ForEach-Object { Write-Output ("  " + $_.FullName) }
    } else {
        Write-Output "Type '$Type' not found."
    }
    exit 1
}

Write-Output ("===== " + $t.FullName + " =====")

Write-Output "--- public properties ---"
$t.Properties |
    Where-Object { $_.Name -match $Filter } |
    Where-Object { $_.GetMethod -and $_.GetMethod.IsPublic } |
    ForEach-Object { Write-Output ("  " + $_.Name + " : " + (Get-TypeName $_.PropertyType)) }

Write-Output "--- public fields ---"
$t.Fields |
    Where-Object { $_.Name -match $Filter -and $_.IsPublic } |
    ForEach-Object {
        $line = "  " + $_.Name + " : " + (Get-TypeName $_.FieldType)
        if ($_.IsStatic) { $line = $line + " (static)" }
        Write-Output $line
    }

Write-Output "--- public methods ---"
$t.Methods |
    Where-Object { $_.Name -match $Filter -and $_.IsPublic -and -not $_.IsGetter -and -not $_.IsSetter } |
    ForEach-Object {
        $ps = ($_.Parameters | ForEach-Object { Get-TypeName $_.ParameterType }) -join ', '
        Write-Output ("  " + $_.Name + "(" + $ps + ") -> " + (Get-TypeName $_.ReturnType))
    }
