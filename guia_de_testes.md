# Guia de testes

## Como executar
```powershell
python -m unittest discover -s tests -t . -v
```
Para rodar só um arquivo: `python -m unittest tests.test_timer_service -v`. Quem preferir `pytest` pode instalar (`pip install pytest`) e rodar `python -m pytest`; os testes são compatíveis.

## Isolamento
Cada teste cria um banco SQLite em pasta temporária, apagada ao final, com usuários fictícios. O relógio dos cronômetros é substituído por um relógio falso (`tests/helpers.py`), então os testes são rápidos e determinísticos. Nada em `data/` é lido ou alterado.

## O que cada arquivo cobre
| Arquivo | Cobertura |
|---|---|
| `test_auth_service.py` | cadastro válido, campos vazios, e-mail e senha inválidos, duplicidade (sem diferenciar maiúsculas), hash e salt, mensagens que não vazam dados, bloqueio por tentativas, atualização de hash antigo |
| `test_persistence.py` | criação do banco, persistência ao reabrir, banco corrompido, cadastro simultâneo, importação do `users.json` (ausente, corrompido, formato inesperado, registros inválidos, repetida) |
| `test_schedule_service.py` | adicionar, validar horários, conflitos, edição, exclusão, isolamento entre usuários, geração automática sem sobrescrever e com avisos |
| `test_timer_service.py` | iniciar/pausar/retomar, sem dupla contagem, tempo baseado no relógio, sem valores negativos, conclusão, pausas, Deep Focus |
| `test_reading_service.py` | estimativa de leitura, separação efetivo/distração, estados inválidos |
| `test_stats_service.py` | usuário novo sem dados fictícios, totais, aproveitamento, histórico de 7 dias, média, isolamento, meta |
| `test_study_session.py` | gravação periódica, conclusão registrada uma vez, pausa não conta como concluída, sem contagem dupla de leitura, aviso de meta, falha de gravação |
| `test_misc.py` | formatação, mensagens do mascote, utilitários de validação |
| `test_ui_wiring.py` | **fiação** entre telas e serviços usando um Flet simulado |

## O que estes testes NÃO provam
`test_ui_wiring.py` usa um módulo `flet` simulado quando o Flet não está instalado. Ele detecta erros de nome, atributo e ligação, mas **não valida a renderização, o layout nem a compatibilidade com a API real do Flet**. Por isso é necessário um teste manual no navegador:

1. Cadastrar uma conta e entrar.
2. Iniciar, pausar, continuar e reiniciar o Pomodoro; ajustar o tempo.
3. Ativar o Deep Focus e tentar pausar, reiniciar, trocar de modo e sair (deve bloquear).
4. Adicionar matérias, provocar um conflito de horário, editar, excluir e usar "Gerar Automático".
5. Registrar uma leitura com distração e conferir as estatísticas.
6. Fechar e reabrir o app: calendário e estatísticas devem continuar.
7. Redimensionar a janela (celular e desktop).
