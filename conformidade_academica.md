# Matriz de conformidade acadêmica

## Parte A — Requisitos da atividade acadêmica

**O enunciado da atividade não foi enviado.** Sem ele não é possível afirmar que o Livro Azul atende ao que o professor pediu. Nenhum requisito acadêmico foi inventado.

| Requisito | Evidência encontrada | Situação | Ação necessária |
|---|---|---|---|
| (todos os requisitos do enunciado) | Enunciado não fornecido | Não foi possível verificar | Enviar o enunciado para preencher esta tabela. Atenção a exigências que podem divergir do projeto atual: linguagem, interface de terminal em vez de web, banco de dados específico, estrutura de pastas, entregáveis (relatório, diagrama, vídeo) |

## Parte B — Requisitos do pedido técnico de revisão

| Requisito | Evidência | Situação | Ação necessária |
|---|---|---|---|
| Auditoria com severidade e distinção entre confirmado e hipótese | `docs/diagnostico.md` | Atendido | — |
| Login/cadastro seguro e validado | `services/auth_service.py`, `models/validation.py`, `tests/test_auth_service.py` | Atendido | Avaliação específica antes de qualquer uso em produção |
| Pomodoro e Deep Focus corretos, sem contagens duplas, tempo por relógio monotônico | `services/timer_service.py`, `tests/test_timer_service.py` | Atendido (lógica) | Conferir manualmente a tela |
| Agenda com validação, conflitos e persistência | `services/schedule_service.py`, `tests/test_schedule_service.py`, `tests/test_persistence.py` | Atendido (lógica) | Conferir manualmente a tela |
| Estatísticas só com dados reais, sem demonstrativos | `services/stats_service.py`, `tests/test_stats_service.py` | Atendido | — |
| Persistência robusta (arquivo ausente, corrompido, concorrência, por usuário) | `repositories/`, `tests/test_persistence.py` | Atendido | — |
| Organização em camadas | Árvore de pastas e `docs/arquitetura.md` | Atendido | — |
| Testes automatizados que não tocam dados reais | `tests/` (105 testes) | Atendido | — |
| Interface preservando identidade visual, estados vazios e de carregamento | `views/` | Parcialmente atendido | Código revisado, mas **a renderização real não foi verificada**. Executar no Flet 0.28.3 e enviar capturas de tela para comparação |
| `requirements.txt` e instruções para Windows/VS Code | `requirements.txt`, `docs/instalacao.md` | Atendido | Validar o passo a passo em uma máquina Windows |
| README e documentação técnica | `README.md`, `docs/` | Atendido | Revisar campos acadêmicos |
| Licença | Não definida | Não atendido (opcional) | Escolher uma licença se for publicar |

## Parte C — Pendências que exigem sua ação
1. Enviar o enunciado da atividade.
2. Rodar o app no navegador com Flet 0.28.3 e percorrer o roteiro de `docs/guia_de_testes.md` (passos manuais).
3. Enviar capturas de tela, ou o erro completo, se algo não funcionar.
4. Confirmar sua versão do Python (`python --version`).
5. Se tiver `users.json` da versão anterior, copiá-lo para `data/`.
6. Decidir a licença e completar dados acadêmicos (disciplina, professor, semestre) somente se a atividade exigir.
