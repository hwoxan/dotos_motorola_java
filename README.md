# dotOS v5.2.1 (`dot11` / Android 11) — Motorola Moto G20 (`java`)

Port não oficial da **dotOS v5.2.1 (Android 11 / Vanilla)** para o **Motorola Moto G20 (`java` — Unisoc T700 `ums512`)**, construído a partir do bring-up `playingNothin` com **SELinux Enforcing**, **Recovery LineageOS 18.1 integrado** e **seletor nativo de 60 Hz / Adaptativo (60–90 Hz) / 90 Hz**.

## Destaques da Build (`v5.2.1-20261224-v2`)

- **Maintainer:** [@pudim](https://t.me/pudim) *(exibido nativamente em Configurações → Sobre o telefone → Versão do Android)*
- **Base:** dotOS v5.2.1 (`dot11` / Android 11) Vanilla — compatível com MindTheGapps
- **Segurança & Biometria:** SELinux **`Enforcing`**, `ro.adb.secure=1` e `BiometricPrompt` **Class 3 Strong (`0:2:15`)** corrigido para funcionar nativamente em apps de banco e cofres de senha
- **Display 60 / Adaptativo / 90 Hz:**
  - Controles nativos em **Configurações → Tela** (taxa mínima e máxima)
  - Botão **Taxa de atualização** nos **Quick Settings** (1 toque alterna `Adaptativo (60–90 Hz) → 90 Hz → 60 Hz`; toque longo abre *Tela*)
- **Recovery integrado:** **LineageOS 18.1 Recovery** embutido no `boot.img` com `ziptool`/`unzip` (instala `MindTheGapps` nativamente), `Enable ADB` e suporte a Virtual A/B
- **Hardware validado em aparelho real:** GPU Mali, Wi-Fi, Bluetooth, 4G/RIL, Áudio, Câmera, Leitor Biométrico, Touch, MotoActions e Customization Hub
- **Integridade verificada:** `boot.img` aprovado nos 5 guardrails anti-brick do u-boot Unisoc (`64 MiB`, header v2, `ramdisk_addr=0x05400000`, patch `2023-03`, `DT_TABLE d7b7ab1e`, `AVBf SHA256_RSA4096`) e `payload.bin` com `2.148 / 2.148` operações válidas (`BAD=0`)

---

## Downloads (`Release v5.2.1-20261224-v2`)

Baixe os arquivos na página de [Releases](https://github.com/hwoxan/dotos_motorola_java/releases/tag/v5.2.1-20261224-v2):

| Arquivo | Descrição | SHA-256 |
| :--- | :--- | :--- |
| [dotOS-R-v5.2.1-java-UNOFFICIAL-20261224-v2-enforcing-90hz-losrec.zip](https://github.com/hwoxan/dotos_motorola_java/releases/download/v5.2.1-20261224-v2/dotOS-R-v5.2.1-java-UNOFFICIAL-20261224-v2-enforcing-90hz-losrec.zip) | ROM completa (OTA A/B, ~945 MB) | `a109e8c7392258334955df3a2243175cf4ba4fb75fffa418f999ac0fca823dd3` |
| [MindTheGapps-signed.zip](https://github.com/hwoxan/dotos_motorola_java/releases/download/v5.2.1-20261224-v2/MindTheGapps-signed.zip) | MindTheGapps Android 11 ARM64 assinado com a chave da build (~186 MB, opcional) | `1bcbacc3b8e528e8812c9d508166fc28126e671e0efdd2672c9fd718b0e303ce` |
| [boot.img](https://github.com/hwoxan/dotos_motorola_java/releases/download/v5.2.1-20261224-v2/boot.img) | Boot + Recovery LineageOS 18.1 integrado (`64 MiB`) | `833b45385bc148ca7996464395d7ac37973a8b4ec685aa4a5d0637fba1ebb5cc` |
| [dtbo.img](https://github.com/hwoxan/dotos_motorola_java/releases/download/v5.2.1-20261224-v2/dtbo.img) | Device Tree Blob Overlay (`8 MiB`) | `8f58093611e6512cafee23c6cf4fed3b6f730386068374926617b0ab718ae55f` |
| [SHA256SUMS.txt](https://github.com/hwoxan/dotos_motorola_java/releases/download/v5.2.1-20261224-v2/SHA256SUMS.txt) | Checksums SHA-256 oficiais | — |

---

## Tutorial de Instalação

### Pré-requisitos
- Bootloader desbloqueado
- PC com **ADB / Fastboot** e drivers USB da Motorola instalados
- `boot.img`, `dotOS-R-v5.2.1-java-UNOFFICIAL-20261224-v2-enforcing-90hz-losrec.zip` e *(opcional)* `MindTheGapps-signed.zip`

### Clean Flash (Primeira instalação / Instalação limpa)

1. **Reinicie para o Bootloader / Fastboot:**
   ```bash
   adb reboot bootloader
   ```
   *Ou desligue o aparelho completamente e segure **Power + Volume Mais** (ou **Power + Volume Menos** até entrar no modo Fastboot).*

2. **Grave o Recovery nos dois slots (`a` e `b`):**
   ```bash
   fastboot flash boot_a boot.img
   fastboot flash boot_b boot.img
   ```
   *Substitua `boot.img` pelo caminho real do arquivo no seu PC.*

3. **Reinicie para o Recovery:**
   ```bash
   fastboot reboot recovery
   ```
   *Certifique-se de que o Recovery abriu no **`Active slot: a`** (caso abra no slot `b`, entre em **Advanced → Enter fastboot**, rode `fastboot --set-active=a` e toque em **Reboot to recovery** direto na tela).*

4. **Formate os dados:**
   - No Recovery, selecione **Factory reset → Format data/factory reset**.

5. **Instale a ROM via sideload:**
   - Selecione **Apply update → Apply from ADB** e rode no PC:
   ```bash
   adb sideload dotOS-R-v5.2.1-java-UNOFFICIAL-20261224-v2-enforcing-90hz-losrec.zip
   ```
   *Substitua pelo caminho real do arquivo ZIP. Em aparelhos A/B é normal o PC encerrar em `~47%` — aguarde concluir `Step 1/2` e `Step 2/2` na tela do celular.*

6. **Instalando GApps *(opcional)*:**
   - **Reinicie para o Recovery** antes de instalar o GApps (**`←` → Advanced → Reboot to recovery**) para alternar para o slot recém-instalado.
   - Selecione **Apply update → Apply from ADB** e rode no PC:
   ```bash
   adb sideload MindTheGapps-signed.zip
   ```
   *O pacote `MindTheGapps-signed.zip` já está assinado com a chave da build e passa na verificação com `result 0`.*

7. **Inicie o sistema:**
   - Volte (**`←`**) e toque em **Reboot system now**.

### Dirty Flash (Atualizando sem apagar seus dados)

1. Reinicie para o **Recovery**.
2. Selecione **Apply update → Apply from ADB**.
3. Envie o novo pacote da ROM:
   ```bash
   adb sideload dotOS-R-v5.2.1-java-UNOFFICIAL-20261224-v2-enforcing-90hz-losrec.zip
   ```
4. Caso precise reinstalar o GApps, vá em **Advanced → Reboot to recovery** e faça o sideload do `MindTheGapps-signed.zip` separadamente.
5. Selecione **Reboot system now**.

*Nota: o Dirty Flash mantém seus apps e dados. Se ocorrer qualquer instabilidade após atualizar, recomenda-se fazer Clean Flash.*

### Notas Rápidas do Moto G20 (`java`)
- **Troca de slot A/B:** o `fastboot` do bootloader não aceita `--set-active`; use sempre o **`fastbootd`** (**Advanced → Enter fastboot** no Recovery) e depois toque em **Reboot to recovery** direto na tela.
- **Taxa de atualização (60 Hz / Adaptativo / 90 Hz):** use o tile **Taxa de atualização** na barra de configurações rápidas (1 toque cicla `Adaptativo → 90 Hz → 60 Hz`; toque longo abre **Configurações → Tela**).
- **Verificação de integridade:** confira sempre o hash `SHA-256` em `SHA256SUMS.txt` antes do sideload para evitar erro 29 (`kDownloadOperationHashMismatch`).

---

## Como Compilar (Port Reproduzível)

Este repositório contém o pacote completo para reproduzir a build da dotOS v5.2.1 do zero:

- `local_manifests/dot_java.xml` — substituições diretas (`LineageOS/android_bootable_recovery`, `hardware/ril`, `external/boringssl`, `gcc 4.9`) + device/vendor/kernel/MotoActions/módulos do `java`
- `patches/01..07-*.patch` — patches cirúrgicos para `build/make`, `frameworks/av`, `frameworks/opt/net/wifi`, `hardware/interfaces`, `system/core`, `system/sepolicy` e `vendor/dot`
- `device_overlay/` — `dot_java.mk` (inclui `ziptool.recovery`), `AndroidProducts.mk` e `vendorsetup.sh`
- `scripts/apply_dotos_java_port.sh` — aplica os 7 patches, overlays, redimensionamento seguro do `super` (`system=1536`, `system_ext=512`, `vendor=1152`, `product=1024 MiB`), remoção de `avb=socko/odmko` nos `fstab.*` e chama `apply_refresh_rate_tile.py`
- `scripts/verify_bootimg.py` e `scripts/verify_ota_payload.py` — validação automatizada dos 5 guardrails anti-brick do Moto G20 e de 100% das operações SHA-256 do `payload.bin`
- `Dockerfile` — ambiente Ubuntu 22.04 pronto para compilação

```bash
repo init -u https://github.com/DotOS/manifest.git -b dot11 --depth=1
mkdir -p .repo/local_manifests
cp local_manifests/dot_java.xml .repo/local_manifests/
repo sync -c --force-sync --no-tags --no-clone-bundle -j4
./scripts/apply_dotos_java_port.sh "$(pwd)"
export _JAVA_OPTIONS="-Xmx4g -XX:+UseParallelGC"
source build/envsetup.sh
lunch dot_java-userdebug
m -j2 bacon
```

---

## Créditos

- **playingNothin** — Device tree, vendor, kernel e bring-up base do Moto G20 (`java`)
- **FelipeCH** — Testes da árvore base do `java`
- **DotOS Team** — ROM base dotOS v5.2.1 (`dot11`)
- **LineageOS Team** — Recovery 18.1 (`android_bootable_recovery`)
- **MindTheGapps** — Pacote GApps Android 11 ARM64
- **Motorola & Unisoc** — Fontes de kernel
