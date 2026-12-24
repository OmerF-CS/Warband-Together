import os
import zipfile

WARBAND_DIR = r"C:\Program Files (x86)\Steam\steamapps\common\MountBlade Warband"
MOD_DIR = os.path.join(WARBAND_DIR, "Modules", "CoopCampaign")
DIST_DIR = os.path.join(WARBAND_DIR, "CoopCampaign", "dist")
ZIP_PATH = os.path.join(DIST_DIR, "CoopCampaign_Adim1_Client.zip")

PLAY_BAT = r"""@echo off
setlocal
cd /d "%~dp0"

if not exist "mb_warband_wse2_x64_coop5.exe" (
    echo [ERRO] Extraia este ZIP diretamente na pasta raiz do MountBlade Warband!
    echo        ^(onde ficam mb_warband_wse2_x64.exe e a pasta Modules^).
    pause
    exit /b 1
)

if not exist "fmodex_wse2.dll" (
    echo [ERRO] WSE2 1.1.5.8 nao encontrado nesta pasta!
    echo        Instale primeiro o WSE2 1.1.5.8 na pasta do Warband e depois extraia este ZIP.
    pause
    exit /b 1
)

if not exist "Modules\Native" (
    echo [ERRO] Pasta Modules\Native nao encontrada!
    pause
    exit /b 1
)

echo [CoopCampaign] Verificando recursos base do Native...
for %%D in (Data languages Music Resource SceneObj Sounds Textures) do (
    if not exist "Modules\CoopCampaign\%%D" (
        echo   Copiando Modules\Native\%%D -^> Modules\CoopCampaign\%%D ...
        xcopy "Modules\Native\%%D\*" "Modules\CoopCampaign\%%D\" /E /I /Y /Q >nul
    )
)

rem Garante que rgl_config.ini do cliente mantenha os parametros de rede corretos
copy /Y "Modules\CoopCampaign\client\rgl_config_template.ini" "Modules\CoopCampaign\client\rgl_config.ini" >nul

echo [CoopCampaign] Iniciando cliente WSE2 CoopCampaign...
start "" "mb_warband_wse2_x64_coop5.exe" --config-path Modules\CoopCampaign\client\rgl_config.ini --module CoopCampaign --no-intro
exit /b 0
"""

DIRECT_IP_BAT = r"""@echo off
setlocal
cd /d "%~dp0"
title CoopCampaign - Tunel Direto UDP 7240

set "HOST_IP=%~1"
if "%HOST_IP%"=="" (
    set /p "HOST_IP=Digite o IP do Host (Radmin VPN / Tailscale / IP Publico): "
)
if "%HOST_IP%"=="" (
    echo [ERRO] Nenhum IP informado.
    pause
    exit /b 1
)

echo [CoopCampaign] Iniciando ponte local 127.0.0.1:7240 -^> %HOST_IP%:7240 ...
echo [CoopCampaign] Mantenha esta janela aberta enquanto joga!
echo [CoopCampaign] No jogo: Multiplayer -^> Join a Campaign -^> Local Area Network ^(LAN^).
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "Modules\CoopCampaign\client\udp_relay.ps1" -RemoteHost "%HOST_IP%" -Port 7240
pause
"""

UDP_RELAY_PS1 = r"""param(
    [Parameter(Mandatory=$true)][string]$RemoteHost,
    [int]$Port = 7240
)

$ErrorActionPreference = "Stop"
$localEp = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, $Port)
$listener = New-Object System.Net.Sockets.UdpClient($localEp)
$listener.Client.ReceiveTimeout = 5

$remoteIp = [System.Net.Dns]::GetHostAddresses($RemoteHost) | Where-Object { $_.AddressFamily -eq 'InterNetwork' } | Select-Object -First 1
if (-not $remoteIp) {
    Write-Host "[ERRO] Nao foi possivel resolver IPv4 para: $RemoteHost" -ForegroundColor Red
    exit 1
}
$serverEp = New-Object System.Net.IPEndPoint($remoteIp, $Port)
Write-Host "[OK] Ponte ativa: 0.0.0.0:$Port -> $($serverEp.Address):$Port" -ForegroundColor Green

$sessions = @{}
$toSrv = 0
$fromSrv = 0
$lastStat = [DateTime]::UtcNow

while ($true) {
    if ($listener.Available -gt 0) {
        $clientEp = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, 0)
        $data = $listener.Receive([ref]$clientEp)
        $key = "$($clientEp.Address):$($clientEp.Port)"
        if (-not $sessions.ContainsKey($key)) {
            $up = New-Object System.Net.Sockets.UdpClient(0)
            $sessions[$key] = @{ Up = $up; ClientEp = $clientEp }
            Write-Host "[Sessao] Jogo local $key conectado a ponte." -ForegroundColor Cyan
        } else {
            $sessions[$key].ClientEp = $clientEp
        }
        [void]$sessions[$key].Up.Send($data, $data.Length, $serverEp)
        $toSrv++
    }

    foreach ($k in @($sessions.Keys)) {
        $s = $sessions[$k]
        while ($s.Up.Available -gt 0) {
            $repEp = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, 0)
            $reply = $s.Up.Receive([ref]$repEp)
            [void]$listener.Send($reply, $reply.Length, $s.ClientEp)
            $fromSrv++
        }
    }

    if (([DateTime]::UtcNow - $lastStat).TotalSeconds -ge 15) {
        Write-Host ("[Stats] Jogo->Servidor: {0} pcts | Servidor->Jogo: {1} pcts" -f $toSrv, $fromSrv)
        $lastStat = [DateTime]::UtcNow
    }

    Start-Sleep -Milliseconds 1
}
"""

README_PT = """========================================================================
Warband Co-op Campaign (Estilo Bannerlord) - Pacote de Teste (Passo 1)
========================================================================

PRE-REQUISITOS:
1. Mount & Blade: Warband (versao 1.174 Steam).
2. WSE2 versao 1.1.5.8 instalado na pasta raiz do Warband.

INSTALACAO (1 MINUTO):
1. Extraia TODO o conteudo deste arquivo ZIP diretamente na pasta raiz
   do seu Mount & Blade: Warband (a mesma pasta onde esta o arquivo
   mb_warband_wse2_x64.exe e a pasta Modules).
2. De dois cliques em:
      play_coop_client.bat
   (Na primeira execucao ele copia automaticamente os recursos visuais/sons
   da sua pasta Modules\\Native para Modules\\CoopCampaign e abre o jogo.)

COMO CONECTAR AO SERVIDOR DO HOST:
Opcao A - Via Radmin VPN (mesma rede virtual):
  1. Conecte-se a sala do Radmin VPN do Host.
  2. Abra o jogo pelo "play_coop_client.bat".
  3. No menu principal, clique em:
     Multiplayer -> Join a Campaign (Entrar em uma Campanha)
  4. Em "Source" (Fonte), escolha: Local Area Network (LAN) e clique em
     Start Search / Refresh.
  5. Selecione "CoopCampaign" na lista e clique em Join!

Opcao B - Caso o servidor NAO apareca na lista LAN (IP Direto / Port Forwarding / VPN sem broadcast):
  1. Antes de procurar na lista LAN, execute "connect_direct_ip.bat"
     e digite o IP do Host (IP do Radmin VPN ou IP Publico).
  2. Deixe a janela do "connect_direct_ip.bat" aberta em segundo plano.
  3. No jogo, va em Multiplayer -> Join a Campaign -> Local Area Network (LAN)
     -> Start Search. O servidor "CoopCampaign" aparecera imediatamente!

O QUE JA FUNCIONA NESTE TESTE (PASSO 1) E O QUE ESPERAR:
- [ATIVO] Servidor dedicado de campanha 64-bit autoritativo rodando o mundo
  de Calradia em tempo real (relogio do mundo e centenas de grupos de IA,
  lordes, caravanas e bandidos sincronizados pelo servidor).
- [ATIVO] Pool de jogadores (ate 16): ao entrar voce recebe seu proprio
  grupo perto de Praven com seu nome de perfil, handshake de versao
  (WELCOME/HELLO) e sincronizacao continua de movimento com os outros
  jogadores no mapa.
- [ATIVO] Ao sair e reconectar, seu grupo e removido/reativado com seguranca.
- [DESATIVADO DE PROPOSITO NO PASSO 1] Entrar em cidades/vilas e iniciar
  batalhas contra bandidos/lordes esta temporariamente cancelado pelo
  servidor neste Passo 1 (para testar apenas estabilidade de rede, ping e
  movimento de 2 jogadores no mapa sem travar).
  * Passo 2: Launcher automatico, criacao/salvamento de personagem e mundo.
  * Passo 3: Cidades, comercio e recrutamento validados pelo servidor.
  * Passo 4: Servidores dedicados de batalha 3D + reforcos dinamicos.
  * Passo 5: Lobby Steam e tunel P2P UDP nativo (sem precisar de VPN).
========================================================================
"""

def main():
    os.makedirs(DIST_DIR, exist_ok=True)
    if os.path.exists(ZIP_PATH):
        os.remove(ZIP_PATH)

    coop5_exe = os.path.join(WARBAND_DIR, "mb_warband_wse2_x64_coop5.exe")
    client_ini = os.path.join(MOD_DIR, "client", "rgl_config.ini")

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        # 1. Patched WSE2 1.1.5.8 client executable
        zf.write(coop5_exe, "mb_warband_wse2_x64_coop5.exe")

        # 2. Helper scripts and Portuguese README
        zf.writestr("play_coop_client.bat", PLAY_BAT.replace("\n", "\r\n"))
        zf.writestr("connect_direct_ip.bat", DIRECT_IP_BAT.replace("\n", "\r\n"))
        zf.writestr("LEIA-ME_PT.txt", README_PT.replace("\n", "\r\n"))
        zf.writestr("Modules/CoopCampaign/client/udp_relay.ps1", UDP_RELAY_PS1.replace("\n", "\r\n"))

        # 3. Client config + template backup (so play_coop_client.bat always restores clean network flags)
        zf.write(client_ini, "Modules/CoopCampaign/client/rgl_config.ini")
        zf.write(client_ini, "Modules/CoopCampaign/client/rgl_config_template.ini")

        # 4. All compiled .txt files, module.ini, module_config.ini, main.bmp in Modules\CoopCampaign
        for fn in sorted(os.listdir(MOD_DIR)):
            full = os.path.join(MOD_DIR, fn)
            if os.path.isfile(full) and fn.lower().endswith((".txt", ".ini", ".bmp")):
                zf.write(full, f"Modules/CoopCampaign/{fn}")

    sz_mb = os.path.getsize(ZIP_PATH) / (1024 * 1024)
    print(f"[OK] Created {ZIP_PATH} ({sz_mb:.2f} MB)")
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        print(f"[OK] Total entries in zip: {len(zf.namelist())}")

if __name__ == "__main__":
    main()
