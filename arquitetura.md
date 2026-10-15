# Arquitetura

## Camadas
```
views  ──►  services  ──►  repositories  ──►  SQLite
   │            │
   └──► models ◄┘   (constantes, entidades, erros, validações)
```
- **views/**: telas Flet. Só leem o estado dos serviços e chamam operações. Cada tela tem `refresh()` (redesenhar) e `on_tick()` (atualização periódica).
- **services/**: regras de negócio, sem importar Flet.
- **repositories/**: SQL parametrizado; única camada que conhece o SQLite.
- **models/**: dados e regras puras (validação de e-mail, senha, horário).

## Fluxo de uma sessão
1. `main.py` cria os serviços uma vez (um único `AuthService`, para que o limite de tentativas valha entre abas) e inicia o servidor web.
2. Cada aba do navegador cria um `LivroAzulApp` com seu próprio estado.
3. No login nasce um `StudySession` (cronômetro + leitura + gravação) e uma thread que chama `tick()` a cada 0,5 s.
4. `tick()` verifica fim de ciclo, coleta os segundos reais acumulados e grava no banco a cada 15 s, ao concluir um ciclo, ao abrir a aba Estatísticas e ao sair.

## Decisões
**Medição de tempo.** `PomodoroTimer` e `ReadingTracker` guardam o instante de fim e calculam o restante pela diferença com `time.monotonic()`. Isso independe de quantas vezes a interface foi atualizada. O relógio é injetável, o que permite testar sem esperar.

**Sem contagem dupla.** Se o Pomodoro de foco está rodando, o tempo de leitura efetiva não é somado de novo às estatísticas (o minuto já foi contado como foco).

**SQLite no lugar de JSON.** Vantagens: gravação atômica, restrição `UNIQUE` para e-mail, consultas por usuário e por dia, segurança com várias abas. Custo: migração do `users.json`, resolvida por `repositories/legacy_import.py` (preserva o arquivo se houver erro; renomeia para `.migrated` apenas quando tudo foi importado). Não há dependência nova (`sqlite3` é da biblioteca padrão).

**Estatísticas.** `daily_totals` guarda segundos por usuário, dia e tipo (`pomodoro`, `leitura`, `distracao`) e é incrementado com `ON CONFLICT DO UPDATE`. Pomodoros concluídos ficam em tabela própria e só são registrados quando o tempo realmente chega a zero. Pausar guarda o tempo estudado, mas não conta como sessão concluída.

**Falha de gravação.** Se o banco falhar, os segundos continuam em memória e a gravação é tentada de novo; o usuário é avisado uma vez pelo mascote.

**Agenda.** O turno é derivado do horário de início (antes de 12h, Manhã; antes de 18h, Tarde; depois, Noite), evitando dado duplicado e inconsistente.

## Esquema do banco (versão 1)
- `users(id, email UNIQUE NOCASE, name, goal, salt, password_hash, iterations, daily_goal_min, created_at)`
- `schedule_entries(id, user_id, day, subject, start_time, end_time)`
- `daily_totals(user_id, day, kind, seconds, PK(user_id, day, kind))`
- `completed_pomodoros(id, user_id, day, completed_at, minutes, deep_focus)`

Todas as tabelas filiadas a `users` usam `ON DELETE CASCADE`.
