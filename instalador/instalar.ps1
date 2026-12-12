# Conker XL - instalador.
# Arma Conker XL en tu PC a partir de TU ROM y TU copia oficial de Conker's Bad Fur Day: Recompiled v0.1.5.
# El paquete no trae código del juego: la parte del mod que lo necesita se reconstruye desde tu ROM.
# Uso normal: doble clic en INSTALAR.bat. Uso avanzado:
#   instalar.ps1 -Exe <ConkerRecomp.exe oficial> -Rom <ROM US> [-Destino <carpeta>] [-SinVentanas]
param([string]$Exe, [string]$Rom, [string]$Destino, [switch]$SinVentanas)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$datos = Join-Path $here 'datos'
if (-not $Destino) { $Destino = Join-Path $here 'Juego' }

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -Language CSharp -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
public static class ConkerXL
{
    public const string RomSha1 = "4cbadd3c4e0729dec46af64ad018050eada4f47a";
    public const string ImageSha1 = "842e3d348e3c8ae0039e2ab367ad492f9b5266d8";
    static uint Be32(byte[] d, int o) { return (uint)(d[o] << 24 | d[o + 1] << 16 | d[o + 2] << 8 | d[o + 3]); }
    public static string Hex(byte[] h) { return BitConverter.ToString(h).Replace("-", "").ToLowerInvariant(); }
    public static string Sha1(byte[] d) { using (var s = SHA1.Create()) return Hex(s.ComputeHash(d)); }
    public static string Sha256(byte[] d) { using (var s = SHA256.Create()) return Hex(s.ComputeHash(d)); }
    // .z64 (big-endian), .v64 (16-bit byteswapped) or .n64 (little-endian) -> .z64; null if it is no N64 ROM.
    public static byte[] ToZ64(byte[] r)
    {
        if (r.Length < 4) return null;
        uint h = Be32(r, 0);
        byte[] o = (byte[])r.Clone();
        if (h == 0x80371240) return o;
        if (h == 0x37804012) { for (int i = 0; i + 1 < o.Length; i += 2) { byte t = o[i]; o[i] = o[i + 1]; o[i + 1] = t; } return o; }
        if (h == 0x40123780) { for (int i = 0; i + 3 < o.Length; i += 4) { byte a = o[i], b = o[i + 1]; o[i] = o[i + 3]; o[i + 1] = o[i + 2]; o[i + 2] = b; o[i + 3] = a; } return o; }
        return null;
    }
    static byte[] RareUnzip(byte[] rom, int off, int len)
    {
        // A 4-byte uncompressed length, then a raw deflate stream (Rare's "rzip").
        using (var ms = new MemoryStream(rom, off + 4, len - 4))
        using (var ds = new DeflateStream(ms, CompressionMode.Decompress))
        using (var o = new MemoryStream()) { ds.CopyTo(o); return o.ToArray(); }
    }
    // Same image as CBFD-Recompiled's recomp/unpack_rom.py (without the code rewrites).
    public static byte[] Unpack(byte[] rom)
    {
        const int InitEnd = 0x2D4B0, Game = 0x42450, Data0 = 0x145ED8, Data1 = 0x15A388, Dbg0 = 0x19EA88, Dbg1 = 0x1A37E0;
        const uint Xor = 0x8039CCCA;
        var starts = new List<int>();
        for (int idx = 1; ; idx++) { uint w = Be32(rom, Game + idx * 4); if (w == 0) break; starts.Add((int)(w ^ Xor)); }
        var o = new MemoryStream();
        o.Write(rom, 0, InitEnd);
        for (int i = 0; i + 1 < starts.Count; i++) { byte[] b = RareUnzip(rom, Game + starts[i], starts[i + 1] - starts[i]); o.Write(b, 0, b.Length); }
        byte[] d = RareUnzip(rom, Game + Data0, Data1 - Data0); o.Write(d, 0, d.Length);
        o.Write(rom, Dbg0, Dbg1 - Dbg0);
        return o.ToArray();
    }
}
'@

function Avisar([string]$texto, [string]$tipo = 'Information') {
    Write-Host $texto
    if (-not $SinVentanas) { [void][System.Windows.Forms.MessageBox]::Show($texto, 'Conker XL', 'OK', $tipo) }
}

function Elegir([string]$titulo, [string]$filtro) {
    $dialogo = New-Object System.Windows.Forms.OpenFileDialog
    try {
        $dialogo.Title = $titulo
        $dialogo.Filter = $filtro
        if ($dialogo.ShowDialog() -ne 'OK') { throw 'Instalación cancelada.' }
        return $dialogo.FileName
    } finally {
        $dialogo.Dispose()
    }
}

function Leer-Json([string]$nombre) {
    $ruta = Join-Path $datos $nombre
    if (-not (Test-Path -LiteralPath $ruta -PathType Leaf)) { throw "Falta datos\$nombre. Descomprime todo el ZIP." }
    Get-Content -LiteralPath $ruta -Encoding UTF8 -Raw | ConvertFrom-Json
}

function Leer-Datos([string]$nombre, [string]$hash) {
    $ruta = Join-Path $datos $nombre
    if (-not (Test-Path -LiteralPath $ruta -PathType Leaf)) { throw "Falta datos\$nombre. Descomprime todo el ZIP." }
    $bytes = [System.IO.File]::ReadAllBytes($ruta)
    if ([ConkerXL]::Sha256($bytes) -ne $hash) { throw "El archivo datos\$nombre no coincide con el ZIP de Conker XL." }
    return ,$bytes
}

function Construir-Mod($receta, [byte[]]$imagen, [string]$nombre) {
    $binario = [byte[]]::new([int]$receta.bytes)
    $posicion = 0
    foreach ($operacion in $receta.operaciones) {
        if ($operacion[0] -eq 'L') {
            $bytes = [Convert]::FromBase64String($operacion[1])
            [Array]::Copy($bytes, 0, $binario, $posicion, $bytes.Length)
            $posicion += $bytes.Length
        } elseif ($operacion[0] -eq 'C') {
            $cantidad = [int]$operacion[2]
            [Array]::Copy($imagen, [int]$operacion[1], $binario, $posicion, $cantidad)
            $posicion += $cantidad
        } else {
            throw "La receta del mod $nombre contiene una operación desconocida."
        }
    }
    if ($posicion -ne $binario.Length -or [ConkerXL]::Sha256($binario) -ne $receta.sha256) {
        throw "El mod $nombre no coincide con la compilación de Conker XL."
    }
    return ,$binario
}

function Guardar-Mod([string]$ruta, $mod) {
    $zip = [System.IO.Compression.ZipFile]::Open($ruta, 'Create')
    try {
        foreach ($entrada in $mod.Contenido.GetEnumerator()) {
            $flujo = $zip.CreateEntry($entrada.Key, 'Optimal').Open()
            try {
                $flujo.Write($entrada.Value, 0, $entrada.Value.Length)
            } finally {
                $flujo.Dispose()
            }
        }
    } finally {
        $zip.Dispose()
    }
}

function Validar-Ancestros([string]$ruta) {
    for ($directorio = [System.IO.DirectoryInfo]::new($ruta); $null -ne $directorio; $directorio = $directorio.Parent) {
        if ($directorio.Exists -and ($directorio.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
            throw "Elige una carpeta de instalación sin redirecciones: $($directorio.FullName)"
        }
    }
}

function Copiar-Contenido([string]$origenDir, [string]$destinoDir) {
    [void][System.IO.Directory]::CreateDirectory($destinoDir)
    foreach ($entrada in Get-ChildItem -LiteralPath $origenDir -Force) {
        if ($entrada.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw "No se puede copiar una redirección de carpeta o archivo: $($entrada.FullName)"
        }
        $destinoEntrada = Join-Path $destinoDir $entrada.Name
        if ($entrada.PSIsContainer) {
            Copiar-Contenido $entrada.FullName $destinoEntrada
        } else {
            [System.IO.File]::Copy($entrada.FullName, $destinoEntrada, $true)
        }
    }
}

function Quitar-Temporal([string]$ruta, [string]$padre) {
    $directorio = [System.IO.DirectoryInfo]::new($ruta)
    if ($directorio.Exists -and $directorio.Parent.FullName -eq $padre -and
        $directorio.Name -match '^\.conkerxl-(instalacion|respaldo)-[0-9a-f]{32}$' -and
        -not ($directorio.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
        try {
            $directorio.Delete($true)
        } catch {
            Write-Warning "No se pudo retirar la carpeta temporal: $ruta"
        }
    }
}

try {
    Write-Host 'Conker XL - instalador' -ForegroundColor Cyan
    $parche = Leer-Json 'parche-exe.json'
    $recetas = Leer-Json 'recetas-mods.json'
    if ($parche.formato -ne 'CONKERXL-PARCHE-EXE-1' -or $recetas.formato -ne 'CONKERXL-RECETAS-2' -or
        $recetas.imagen_sha1 -ne [ConkerXL]::ImageSha1) {
        throw 'Los datos del paquete no son compatibles con este instalador.'
    }

    if (-not $Exe) {
        Avisar ("Paso 1 de 2: elige el ConkerRecomp.exe de tu Conker's Bad Fur Day: Recompiled v0.1.5 oficial (Windows)." +
                [Environment]::NewLine + 'Descarga oficial: https://github.com/sciaschi/CBFD-Recompiled/releases')
        $Exe = Elegir 'Paso 1 de 2: ConkerRecomp.exe oficial v0.1.5' 'ConkerRecomp.exe|ConkerRecomp.exe|Programas (*.exe)|*.exe'
    }
    $exeRuta = (Get-Item -LiteralPath $Exe).FullName
    $origen = [System.IO.Path]::GetDirectoryName($exeRuta)
    $destinoFinal = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destino)
    $destinoFinal = $destinoFinal.TrimEnd('\')
    $padre = [System.IO.Path]::GetDirectoryName($destinoFinal)
    if (-not $padre -or $origen -eq $destinoFinal -or
        $origen.StartsWith($destinoFinal + '\', [StringComparison]::OrdinalIgnoreCase) -or
        $destinoFinal.StartsWith($origen.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Elige otra carpeta para Conker XL, separada de la carpeta del ejecutable seleccionado.'
    }
    Validar-Ancestros $destinoFinal

    $exeBytes = [System.IO.File]::ReadAllBytes($exeRuta)
    $exeSha = [ConkerXL]::Sha256($exeBytes)
    if ($exeSha -ne $parche.sha256_parcheado) {
        if ($exeSha -ne $parche.sha256_oficial) {
            throw "Conker XL requiere el ConkerRecomp.exe de Conker's Bad Fur Day: Recompiled v0.1.5 para Windows."
        }
        foreach ($tramo in $parche.parches) {
            $hex = [string]$tramo[1]
            $nuevo = [byte[]]::new($hex.Length / 2)
            for ($i = 0; $i -lt $nuevo.Length; $i++) { $nuevo[$i] = [Convert]::ToByte($hex.Substring($i * 2, 2), 16) }
            [Array]::Copy($nuevo, 0, $exeBytes, [int]$tramo[0], $nuevo.Length)
        }
    }
    if ([ConkerXL]::Sha256($exeBytes) -ne $parche.sha256_parcheado) {
        throw 'El parche del ejecutable no dio el resultado esperado. Vuelve a descomprimir el ZIP.'
    }
    foreach ($nombre in 'dxcompiler.dll', 'dxil.dll', 'SDL2.dll') {
        if (-not (Test-Path -LiteralPath (Join-Path $origen $nombre) -PathType Leaf)) {
            throw "Junto al ejecutable falta $nombre. Elige la carpeta completa del port descomprimido."
        }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $origen 'assets') -PathType Container)) {
        throw 'Junto al ejecutable falta la carpeta assets del port.'
    }

    if (-not $Rom) {
        Avisar 'Paso 2 de 2: elige tu ROM de Conker''s Bad Fur Day para Nintendo 64, versión de Estados Unidos.'
        $Rom = Elegir 'Paso 2 de 2: tu ROM de Conker''s Bad Fur Day (USA)' 'ROM de N64 (*.z64;*.n64;*.v64)|*.z64;*.n64;*.v64|Todos los archivos (*.*)|*.*'
    }
    Write-Host 'Revisando la ROM...'
    $romBytes = [ConkerXL]::ToZ64([System.IO.File]::ReadAllBytes((Get-Item -LiteralPath $Rom).FullName))
    if ($null -eq $romBytes -or [ConkerXL]::Sha1($romBytes) -ne [ConkerXL]::RomSha1) {
        throw "Conker XL requiere la ROM original de Conker's Bad Fur Day (USA)."
    }
    $imagen = [ConkerXL]::Unpack($romBytes)
    if ([ConkerXL]::Sha1($imagen) -ne [ConkerXL]::ImageSha1) { throw 'No se pudo verificar el código desempacado de la ROM.' }

    Write-Host 'Reconstruyendo los dos mods...'
    $mods = @(
        @{ Id = 'conker_participant_vectors'; Base = 'conkerxl_mod' }
        @{ Id = 'conker_numeric_pilot'; Base = 'conkerxl_menu_mod' }
    )
    foreach ($mod in $mods) {
        $simbolos = $mod.Base + '_syms.bin'
        $manifiesto = $mod.Base + '.json'
        $mod.Contenido = @{
            'mod_binary.bin' = (Construir-Mod $recetas.mods.($mod.Id) $imagen $mod.Id)
            'mod_syms.bin' = (Leer-Datos $simbolos $recetas.archivos.$simbolos)
            'mod.json' = (Leer-Datos $manifiesto $recetas.archivos.$manifiesto)
        }
    }
    $dll = Leer-Datos 'conker_host_hooks.dll' $recetas.archivos.'conker_host_hooks.dll'

    # Keep the destination untouched until every component is staged next to it.
    $mutexId = [ConkerXL]::Sha256([Text.Encoding]::UTF8.GetBytes($destinoFinal.ToUpperInvariant()))
    $mutex = [Threading.Mutex]::new($false, 'Local\ConkerXL-' + $mutexId)
    $bloqueado = $false
    $id = [Guid]::NewGuid().ToString('N')
    $temporal = Join-Path $padre ".conkerxl-instalacion-$id"
    $respaldo = Join-Path $padre ".conkerxl-respaldo-$id"
    try {
        try {
            $bloqueado = $mutex.WaitOne(0)
        } catch [System.Threading.AbandonedMutexException] {
            $bloqueado = $true
        }
        if (-not $bloqueado) { throw 'Ya hay otra instalación en esta carpeta.' }
        Validar-Ancestros $destinoFinal
        $hayInstalacion = [System.IO.Directory]::Exists($destinoFinal)
        if ($hayInstalacion) {
            $exeExistente = Join-Path $destinoFinal 'ConkerRecomp.exe'
            if ([IO.File]::Exists($exeExistente) -and
                [ConkerXL]::Sha256([IO.File]::ReadAllBytes($exeExistente)) -eq $parche.sha256_oficial) {
                throw 'La carpeta de destino contiene una copia oficial. Elige otra carpeta para Conker XL.'
            }
            Copiar-Contenido $destinoFinal $temporal
        } else {
            [void][System.IO.Directory]::CreateDirectory($temporal)
        }
        foreach ($nombre in 'dxcompiler.dll', 'dxil.dll', 'SDL2.dll', 'LICENSE', 'LICENSE-GPL-3.0.txt', 'LICENSES.txt', 'README.txt') {
            $archivo = Join-Path $origen $nombre
            if ([System.IO.File]::Exists($archivo)) {
                $copia = if ($nombre -eq 'README.txt') { 'README-ConkerRecompiled.txt' } else { $nombre }
                [System.IO.File]::Copy($archivo, (Join-Path $temporal $copia), $true)
            }
        }
        Copiar-Contenido (Join-Path $origen 'assets') (Join-Path $temporal 'assets')
        foreach ($nombre in 'LICENSE-GPL-3.0.txt', 'CREDITOS.md') {
            [System.IO.File]::Copy((Join-Path $here $nombre), (Join-Path $temporal $nombre), $true)
        }

        [System.IO.File]::WriteAllBytes((Join-Path $temporal 'ConkerRecomp.exe'), $exeBytes)
        $carpetaMods = Join-Path $temporal 'mods'
        [void][System.IO.Directory]::CreateDirectory($carpetaMods)
        foreach ($mod in $mods) {
            $archivo = Join-Path $carpetaMods ($mod.Id + '.nrm')
            [System.IO.File]::Delete($archivo)
            Guardar-Mod $archivo $mod
        }
        [System.IO.File]::WriteAllBytes((Join-Path $carpetaMods 'conker_host_hooks.dll'), $dll)
        $orden = @('conker_numeric_pilot', 'conker_participant_vectors')
        $modsJson = @{ enabled_mods = $orden; latest_game_mode = ''; mod_order = $orden } | ConvertTo-Json
        $utf8 = [System.Text.UTF8Encoding]::new($false)
        [System.IO.File]::WriteAllText((Join-Path $temporal 'mods.json'), $modsJson, $utf8)
        $portable = Join-Path $temporal 'portable.txt'
        if (-not [System.IO.File]::Exists($portable)) { [System.IO.File]::WriteAllText($portable, '', $utf8) }

        if ($hayInstalacion) { [System.IO.Directory]::Move($destinoFinal, $respaldo) }
        try {
            [System.IO.Directory]::Move($temporal, $destinoFinal)
        } catch {
            if ($hayInstalacion) {
                try {
                    [System.IO.Directory]::Move($respaldo, $destinoFinal)
                } catch {
                    throw "No se pudo restaurar la instalación automáticamente. La copia anterior está en $respaldo"
                }
            }
            throw
        }
        if ($hayInstalacion) { Quitar-Temporal $respaldo $padre }
    } finally {
        if ($bloqueado) {
            Quitar-Temporal $temporal $padre
            $mutex.ReleaseMutex()
        }
        $mutex.Dispose()
    }

    Avisar ("¡Listo! Conker XL quedó instalado en:" + [Environment]::NewLine + $destinoFinal +
            [Environment]::NewLine + "Ábrelo con 'JUGAR CONKER XL.bat' y elige la misma ROM cuando el juego la pida.")
} catch {
    Avisar $_.Exception.Message 'Error'
    exit 1
}
