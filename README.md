# Mac Island & Dock Plus

Um fork do mod do [Windhawk](https://windhawk.net)
**[Mac Island & Dock](https://windhawk.net/mods/mac-island-dock)**, de
[caliberda](https://github.com/cesarkali), com mudanças na barra superior, na
pílula e na dock para ficar mais perto do macOS.

Desde a versão 3.5.0 do original, quase tudo o que este fork tinha feito por
conta própria passou a existir no mod original (barra em todos os monitores,
itens nas pontas da barra, nome do app em foco, cores seguindo o modo claro e
escuro, fonte, porcentagem da bateria, dock recortada, separador da dock,
agendas .ics). O fork agora é a 3.5.0 com o que ainda falta nela.

## O que o fork acrescenta à 3.5.0

- **Clima** em redes com IPv6 que não alcança o servidor, e busca da cidade
  que entende "Cidade - UF" e prefere o país do usuário.
- **Migração das configurações do fork antigo** (base 1.0.0) para as
  equivalentes do original, uma única vez.

O fork antigo, com o código próprio daqueles recursos, continua no branch
`main` até a versão `b0996a7`.

## O que o fork tira do original

- Os idiomas que não são português e inglês, e o "Ajude a traduzir".
- O manual embutido na página do mod (ficam os créditos e a licença).
- O pet (Faísca), com seus sons, jogos e opções.

## Instalar

1. No Windhawk, **Criar novo mod**.
2. No editor, apague tudo e cole o conteúdo de
   [`mac-island-dock-fork.wh.cpp`](mac-island-dock-fork.wh.cpp).
3. **Compilar** (Ctrl+B).
4. Desative o **Mac Island & Dock** original, se estiver instalado (os dois
   juntos mostram duas ilhas).

Para a dock ter espaço para os ícones crescerem, deixe a barra de tarefas mais
alta com o mod
[Taskbar height and icon size](https://windhawk.net/mods/taskbar-icon-size)
(por exemplo, 72 px).

## Desenvolvimento

- `check.sh` — procura erros de compilação com o compilador do próprio
  Windhawk, sem instalar.
- `deploy.ps1` — copia o código para a área de transferência, para colar no
  editor do Windhawk.
- `update-upstream.sh` — traz uma versão nova do mod original para o branch
  `upstream`, reaplica as mudanças do fork no branch atual, compila para
  conferir, registra e copia o resultado. Se a versão nova mexeu num trecho
  do fork, para e lista os conflitos. `./update-upstream.sh -n` só diz se há
  versão nova.
- `tools/slim.py` — tira de cada versão do original os outros idiomas e o
  manual, antes da mescla (chamado pelo `update-upstream.sh`).
- `tools/keep-removed.py` — na mescla, mantém o pet de fora quando o original
  mexe nele; qualquer outro conflito fica para resolver à mão.
- `hooks/pre-commit` — recusa o commit de um mod que não compila. Ligue uma
  vez por cópia do repositório: `git config core.hooksPath hooks`.
- `tools/edgelog.cpp` — registra o que está na tela quando o mouse chega na
  borda de baixo (para depurar a dock que não aparece).

## Licença e créditos

GPL-3.0, como o original.

- **Mac Island & Dock**: [caliberda](https://github.com/cesarkali)
  ([caliberda.com.br](https://caliberda.com.br)).
- A parte que alcança a árvore XAML da barra de tarefas vem do mod **Taskbar
  tray auto-hide (show on hover)**, de [m417z](https://github.com/m417z).
