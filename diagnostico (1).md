# Diagnóstico técnico da versão anterior (`main.py`, arquivo único)

Base da análise: leitura do código do arquivo único `main.py` (cerca de 1.600 linhas) que foi gerado antes desta revisão. **A versão anterior nunca foi executada com o Flet real durante a análise** (o ambiente de análise não tinha Flet nem internet). Por isso, cada item abaixo é classificado como **Confirmado** (comprovado lendo o código ou reproduzido em teste) ou **Hipótese** (depende de execução no Flet real).

Gravidade: **Crítico** (perda de dados ou segurança grave), **Alto** (funcionalidade importante), **Médio** (comportamento incorreto em certas situações), **Baixo** (qualidade/organização).

## Problemas confirmados

| # | Gravidade | Problema | Causa | Impacto | Correção |
|---|---|---|---|---|---|
| 1 | Crítico | JSON corrompido apaga todas as contas | `_load_users` devolvia `{}` ao falhar a leitura; o cadastro seguinte regravava o arquivo só com o novo usuário | Perda de todos os usuários | Banco SQLite; JSON antigo só é lido para importação, preservado se corrompido (`test_json_corrompido_e_preservado_e_reportado`) |
| 2 | Crítico | Gravação não atômica | `open(..., "w")` direto no arquivo | Queda no meio da gravação corrompe o arquivo | SQLite com transações |
| 3 | Alto | Agenda, sessões, estatísticas e meta não persistiam | Tudo ficava no dicionário `S`, recriado no logout e a cada recarga da página | Dados perdidos ao sair ou fechar | Tabelas `schedule_entries`, `daily_totals`, `completed_pomodoros` e coluna `daily_goal_min` |
| 4 | Alto | Dados demonstrativos apresentados como reais | Histórico `[95, 120, 60, ...]` fixo entrava no cálculo da média e na frase "Hoje: X acima da média" | Número falso exibido ao usuário | Removido. Sem histórico, a tela mostra um aviso (`test_usuario_novo_nao_tem_dados_demonstrativos`) |
| 5 | Médio | Conflito de horário silencioso | `pick_slot` devolvia o primeiro horário do turno quando os dois já estavam ocupados | Duas matérias no mesmo horário sem aviso | Detecção de sobreposição; mensagem de conflito; "Gerar Automático" tenta horários alternativos e avisa quando não há vaga |
| 6 | Médio | "Gerar Automático" apagava o calendário sem perguntar | `S["schedule"] = plan` | Perda de dados do usuário | Diálogo: substituir tudo ou manter e preencher horários livres |
| 7 | Médio | Edição sem validação de horário | O campo de horário era texto livre | Registros inválidos | Validação `HH:MM`, fim depois do início, dia válido |
| 8 | Médio | Tempo medido por contagem de `sleep(1)` | Cada passo do laço subtraía 1 s, ignorando atrasos de atualização | Cronômetro atrasa em relação ao relógio real | Relógio monotônico; o tempo restante é calculado pela diferença (`test_tempo_baseado_no_relogio_e_nao_no_numero_de_ticks`) |
| 9 | Médio | Mensagens de login revelam se a conta existe; sem limite de tentativas | "Conta não encontrada" x "Senha incorreta" | Enumeração de contas e tentativa ilimitada de senhas | Mensagem única e bloqueio temporário |
| 10 | Médio | Política de senha e custo do hash fracos | Mínimo de 6 caracteres; PBKDF2 com 120.000 iterações | Senhas fáceis; hash abaixo do recomendado atualmente | Mínimo de 8 com letras e números; 600.000 iterações; hashes antigos atualizados no login |
| 11 | Médio | Trava só protegia threads do mesmo processo | `threading.Lock` + leitura/escrita do arquivo inteiro | Duas execuções simultâneas se sobrescrevem | Restrição `UNIQUE` e transações do SQLite (`test_cadastro_duplicado_concorrente_so_cria_um`) |
| 12 | Médio | Aproveitamento mostrava 0% sem dados | Cálculo devolvia zero quando não havia registro | Passa a impressão de desempenho ruim | Mostra "—" quando não há dados |
| 13 | Baixo | Arquivo monolítico, estado em closures, código duplicado | Tudo em `main()`; `on_start`/`on_start_silent`; dois laços de cronômetro quase iguais | Difícil testar e manter | Separação em models, repositories, services e views |
| 14 | Baixo | Sem `requirements.txt`, testes e README | — | Difícil reproduzir | Adicionados |
| 15 | Baixo | Rótulo "Resetar" | — | Texto informal | Trocado para "Reiniciar" |

## Hipóteses (precisam de teste no Flet real)

- A API usada (`ft.Colors`, `ft.Icons`, `ft.ControlState`, `page.open`, `Slider.on_change_end`, `ft.app`) existe na 0.28.3. Assumido pela documentação; não verificado por execução.
- Um toque em botão desabilitado chega ao `GestureDetector` pai (usado no botão "Pausar" do Deep Focus). Se não chegar, as demais tentativas de saída continuam gerando alerta.
- Atualizar controles a partir de threads funciona sem erro. É o uso previsto pelo Flet; foi protegido com `try/except` e relógio monotônico.
- Layout em telas pequenas (celular) e contraste real das cores.

## Limitações que não são defeito de código

- Navegadores não permitem impedir que o usuário feche ou recarregue a aba; o Deep Focus bloqueia apenas os controles do aplicativo.
