# 📖 Manual do Usuário - RedeCanais CLI

## Índice
1. [Sobre o Projeto](#sobre-o-projeto)
2. [Instalação](#instalação)
   - [Linux (todas distribuições)](#linux-todas-distribuições)
   - [Windows 10/11](#windows-1011)
   - [macOS](#macos)
3. [Primeiros Passos](#primeiros-passos)
4. [Navegação](#navegação)
   - [Menu Principal](#menu-principal)
   - [Filmes & Séries](#filmes--séries)
   - [Canais de TV Ao Vivo](#canais-de-tv-ao-vivo)
   - [Busca](#busca)
   - [Favoritos & Histórico](#favoritos--histórico)
   - [Configurações](#configurações)
5. [Reprodução de Vídeo](#reprodução-de-vídeo)
   - [Players Suportados](#players-suportados)
   - [Configuração de Áudio](#configuração-de-áudio)
6. [Configuração Avançada](#configuração-avançada)
7. [Solução de Problemas](#solução-de-problemas)
8. [Licença](#licença)

---

## 1. Sobre o Projeto

O **RedeCanais CLI** é um cliente de terminal avançado para assistir filmes, séries, animes, novelas, desenhos e canais de TV ao vivo diretamente do terminal, sem necessidade de navegador web.

### Funcionalidades
- ✅ Catálogo de filmes e séries com paginação
- ✅ 127+ canais de TV ao vivo por categoria
- ✅ Busca de conteúdo por título
- ✅ Sistema de favoritos e histórico
- ✅ Reprodução via mpv, VLC, Celluloid ou navegador
- ✅ Suporte a múltiplas distribuições Linux e Windows 10/11
- ✅ Cache inteligente para carregamento rápido
- ✅ Configuração de dispositivo de áudio
- ✅ Instalador universal multiplataforma

---

## 2. Instalação

### Linux (todas distribuições)

O instalador detecta automaticamente sua distribuição e gerenciador de pacotes (apt, dnf, pacman, zypper, apk, xbps-install).

```bash
# Clone o repositório
git clone https://github.com/DeuzimarViana/filme-series-todos-os-canais-sem-anucios-gratis.git
cd filme-series-todos-os-canais-sem-anucios-gratis

# Execute o instalador universal
python3 install.py

# Ou use o script shell
./install.sh install
```

Após a instalação, adicione `~/.local/bin` ao seu PATH se ainda não estiver:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

Execute com:
```bash
redecanais
```

### Windows 10/11

```cmd
:: Clone o repositório
git clone https://github.com/DeuzimarViana/filme-series-todos-os-canais-sem-anucios-gratis.git
cd filme-series-todos-os-canais-sem-anucios-gratis

:: Execute o instalador
py install.py
:: ou
python install.py
```

Execute com:
```cmd
redecanais.bat
```

Ou diretamente:
```cmd
python redecanais_cli.py
```

### macOS

```bash
python3 install.py
```

O instalador tentará instalar mpv e vlc via Homebrew se disponível.

---

## 3. Primeiros Passos

Ao executar o programa, você verá o banner personalizado seguido do menu principal:

```
╔═══════════════════════════════════════════════════════════════════════════════╗
║                         ██████╗ ███████╗██████╗                             ║
║                    🎬  RedeCanais CLI v2.1  📺                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝

  1. 🎬  Filmes & Séries
  2. 📺  Canais de TV Ao Vivo
  3. 🔍  Buscar Conteúdo
  4. ⭐  Favoritos
  5. 📜  Histórico
  6. 📂  Categorias
  7. 👤  Conta / Login
  8. ⚙️  Configurações
  9. 🧹  Limpar Cache
  10. 🚪  Sair

Selecione uma opção [1/2/3/4/5/6/7/8/9/10] (1):
```

---

## 4. Navegação

### Menu Principal

| Opção | Descrição |
|-------|-----------|
| 1 | Filmes & Séries - Navegar catálogo de vídeos |
| 2 | Canais de TV Ao Vivo - Assistir canais ao vivo |
| 3 | Buscar Conteúdo - Pesquisar por título |
| 4 | Favoritos - Ver seus vídeos salvos |
| 5 | Histórico - Ver o que assistiu recentemente |
| 6 | Categorias - Navegar por gênero |
| 7 | Conta / Login - Fazer login na conta |
| 8 | Configurações - Ajustar player, qualidade, etc. |
| 9 | Limpar Cache - Limpar cache de páginas |
| 10 | Sair - Encerrar o programa |

### Teclas de Atalho

| Tecla | Ação |
|-------|------|
| 1-9 | Selecionar item do menu |
| N | Próxima página |
| P | Página anterior |
| B | Buscar |
| V | Voltar |
| Enter | Confirmar / Reproduzir |
| Ctrl+C | Sair do programa |

### Filmes & Séries

No menu de Filmes & Séries você encontra:
- **Novos Lançamentos** - Conteúdo mais recente
- **Mais Populares** - Conteúdo mais acessado
- **Filmes** - Apenas filmes
- **Séries** - Apenas séries
- **Por Categoria** - Filtrar por gênero
- **Buscar Filme/Série** - Pesquisar específico

Ao selecionar um vídeo, você verá opções para reproduzir ou adicionar aos favoritos.

### Canais de TV Ao Vivo

- **Todos os Canais** - Lista completa dos 127+ canais
- **Por Categoria** - Filtrar por categoria (Esportes, Filmes, Notícias, etc.)
- **Buscar Canal** - Pesquisar canal pelo nome
- **Favoritos** - Canais favoritos

### Busca

Use a opção "Buscar Conteúdo" no menu principal ou "Buscar Filme/Série" no menu de vídeos para pesquisar por título. Exemplo: digite "batman" para encontrar todos os conteúdos relacionados ao Batman.

---

## 5. Reprodução de Vídeo

### Players Suportados

O programa detecta automaticamente players instalados no sistema:

| Player | Comando | Observação |
|--------|---------|------------|
| mpv | `mpv` | Recomendado - leve e rápido |
| VLC | `vlc` | Máximo suporte a codecs |
| Celluloid | `celluloid` | Interface GTK para mpv |
| Navegador | - | Abre no navegador padrão |

### Configuração de Áudio

Se você não estiver ouvindo áudio, pode ser necessário configurar o dispositivo de saída correto.

#### Detectar dispositivos disponíveis:

```bash
aplay -l
```

Exemplo de saída:
```
placa 0: NVidia [HDA NVidia], dispositivo 3: HDMI 0 [HDMI 0]
placa 1: Device [USB Audio Device], dispositivo 0: USB Audio [USB Audio]
```

#### Configurar no arquivo de configuração:

Edite `~/.config/redecanais_cli/config.json`:

```json
{
  "audio_output": "alsa",
  "audio_device": "alsa/hw:1",
  "player": "mpv",
  "quality_preference": "1080p"
}
```

| Configuração | Valores | Descrição |
|-------------|---------|-----------|
| `audio_output` | `auto`, `alsa`, `pulse`, `jack`, `null` | Driver de áudio do mpv |
| `audio_device` | `alsa/hw:0`, `alsa/hw:1`, etc. | Dispositivo específico de saída |
| `player` | `mpv`, `vlc`, `celluloid`, `navegador` | Player de vídeo preferido |
| `quality_preference` | `4K`, `1080p`, `720p`, `480p`, `Auto` | Qualidade de vídeo preferida |

---

## 6. Configuração Avançada

O arquivo de configuração fica em:
- **Linux/macOS:** `~/.config/redecanais_cli/config.json`
- **Windows:** `%APPDATA%\redecanais_cli\config.json`

### Exemplo completo do config.json:

```json
{
  "player": "mpv",
  "quality_preference": "1080p",
  "auto_play": false,
  "show_thumbnails": true,
  "items_per_page": 20,
  "cache_ttl": 300,
  "language": "pt-BR",
  "theme": "default",
  "audio_output": "alsa",
  "audio_device": "alsa/hw:1",
  "favorites": [],
  "watch_history": [],
  "download_path": "/home/usuario/Videos/RedeCanais",
  "download_quality": "best"
}
```

### Alterar player via configuração direta:

```bash
echo '{"player": "vlc"}' > ~/.config/redecanais_cli/config.json
```

---

## 7. Solução de Problemas

### "Nenhum player encontrado"
Instale pelo menos um player:
```bash
# Ubuntu/Debian
sudo apt install mpv vlc

# Fedora
sudo dnf install mpv vlc

# Arch
sudo pacman -S mpv vlc

# Windows
:: Use winget ou instale manualmente
winget install video.mpv
winget install VideoLAN.VLC
```

### "Áudio não está funcionando"
1. Execute `aplay -l` para listar dispositivos de áudio
2. Configure `audio_device` no `config.json` com o dispositivo correto
3. Exemplo: `"audio_device": "alsa/hw:1"`

### "Stream não encontrado (403)"
Alguns canais podem exigir autenticação ou estarem temporariamente fora do ar. Tente outro canal ou aguarde alguns minutos.

### "Erro 404 na página do canal"
Os links individuais de canais podem mudar. Use sempre a opção "Todos os Canais" no menu para obter a lista atualizada.

### "Programa não inicia"
Verifique se todas as dependências estão instaladas:
```bash
pip3 install -r requirements.txt
```

---

## 8. Licença

Este projeto está licenciado sob a **MIT License**. Veja o arquivo [LICENSE](LICENSE) para detalhes.

Resumo dos direitos:
- ✅ Uso comercial permitido
- ✅ Modificação permitida
- ✅ Distribuição permitida
- ✅ Uso privado permitido
- ❌ Não inclui garantia
- ❌ Não inclui responsabilidade do autor

---

## Suporte

Para problemas ou sugestões, abra uma issue no repositório:
https://github.com/DeuzimarViana/filme-series-todos-os-canais-sem-anucios-gratis/issues

---

**Desenvolvido com ❤️ para entusiastas de terminal**
