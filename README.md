# Livro Azul

Aplicação web de produtividade e organização dos estudos, feita em Python com [Flet](https://flet.dev) e executada no navegador. Projeto acadêmico.

## Apresentação

O Livro Azul reúne em uma só tela as ferramentas que estudantes universitários e concurseiros costumam usar separadas: cronômetro Pomodoro, calendário de estudos, controle de leitura, estatísticas e um assistente (o "Livrinho Guia") que incentiva o usuário durante o uso. Visual escuro, com destaques em ciano.

## Problema, objetivos e público

**Problema:** estudar sem rotina definida e sem medir o tempo realmente dedicado dificulta a constância e esconde a procrastinação.

**Objetivo geral:** oferecer uma ferramenta simples que ajude o estudante a planejar, executar e acompanhar seus estudos.

**Objetivos específicos**
- Permitir foco em blocos de tempo (Pomodoro) e em blocos sem interrupção (Deep Focus).
- Organizar matérias e horários da semana sem conflitos.
- Medir tempo efetivo de estudo e tempo de distração.
- Mostrar estatísticas calculadas somente a partir de dados reais do usuário.

**Público-alvo:** estudantes universitários e candidatos a concursos.

## Funcionalidades implementadas

| Funcionalidade | Situação |
|---|---|
| Cadastro e login (senha com PBKDF2 + salt, bloqueio temporário após tentativas erradas) | Implementada e testada (testes automatizados) |
| Pomodoro: iniciar, pausar, continuar, reiniciar; foco de 5 a 120 min; pausas curta e longa | Lógica testada; tela verificada apenas por teste de fiação |
| Deep Focus: bloqueia pausar, reiniciar, trocar de modo e sair até o fim | Lógica testada; tela verificada apenas por teste de fiação |
| Calendário: adicionar, editar, excluir, detecção de conflito de horário, "Gerar Automático" por turno | Lógica testada; tela verificada apenas por teste de fiação |
| Leitura: estimativa de tempo e separação entre tempo efetivo e distração | Lógica testada; tela verificada apenas por teste de fiação |
| Estatísticas: tempo estudado, aproveitamento, pomodoros concluídos, meta diária, comparativo de 7 dias | Cálculo testado; tela verificada apenas por teste de fiação |
| Assistente "Livrinho Guia" com mensagens por ação | Mensagens testadas; exibição verificada apenas por teste de fiação |
| Persistência em SQLite (usuários, calendário, tempos e pomodoros por usuário) | Implementada e testada |
| Importação automática do `users.json` da versão anterior | Implementada e testada |

## Tecnologias

Python 3.10 ou superior, Flet 0.28.3, SQLite (módulo `sqlite3` da biblioteca padrão) e `unittest` para os testes. Não há outras dependências.

## Estrutura de pastas

```
LivroAzul/
├── src/
│   ├── main.py              inicia o servidor web do Flet
│   ├── app.py               monta serviços, telas e o ciclo de atualização
│   ├── config.py            caminhos, porta e parâmetros
│   ├── models/              constantes, entidades, erros e validações
│   ├── repositories/        acesso ao SQLite e importação do users.json antigo
│   ├── services/            regras de negócio (sem dependência do Flet)
│   └── views/               telas e componentes visuais (Flet)
├── tests/                   testes automatizados
├── docs/                    documentação técnica e acadêmica
├── data/                    banco de dados local (não vai para o GitHub)
├── requirements.txt
└── README.md
```

## Instalação e execução (Windows)

Resumo; o passo a passo completo está em [docs/instalacao.md](docs/instalacao.md).

```powershell
cd LivroAzul
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\main.py
```

O navegador abre em `http://localhost:8550`. Para encerrar, volte ao terminal e pressione `Ctrl+C`.

## Testes

```powershell
python -m unittest discover -s tests -t . -v
```

Os testes usam bancos temporários e dados fictícios; não tocam nos seus dados. Detalhes em [docs/guia_de_testes.md](docs/guia_de_testes.md).

## Arquitetura (resumo)

- **views** só desenham a tela e chamam os serviços.
- **services** guardam as regras (autenticação, agenda, cronômetros, estatísticas) e não conhecem o Flet; por isso são testáveis sem abrir o navegador.
- **repositories** são a única camada que conhece o SQLite.
- Os cronômetros medem o tempo com relógio monotônico (`time.monotonic`), não contando "ticks", então atrasos de interface não distorcem o tempo.

Mais detalhes e decisões em [docs/arquitetura.md](docs/arquitetura.md).

## Armazenamento de dados

Arquivo único `data/livro_azul.db` (SQLite), com tabelas `users`, `schedule_entries`, `daily_totals` e `completed_pomodoros`. Todos os dados são filtrados por usuário. O SQLite foi escolhido no lugar de JSON porque garante gravação atômica e evita corrupção quando há mais de uma sessão aberta. Se existir um `users.json` da versão anterior em `data/`, na raiz do projeto ou em `src/`, ele é importado na primeira execução e renomeado para `users.json.migrated`.

## Considerações de segurança

- Senhas guardadas apenas como hash PBKDF2-HMAC-SHA256 (600.000 iterações) com salt individual; hashes antigos (120.000) são atualizados no primeiro login.
- Mensagem única para "e-mail ou senha incorretos" (não revela se a conta existe) e bloqueio por 60 s após 5 falhas.
- Consultas SQL parametrizadas; campos com limite de tamanho e validação.
- **Não é um sistema pronto para produção:** não há HTTPS, recuperação de senha, verificação de e-mail nem auditoria. O servidor deve ser usado localmente.

## Limitações conhecidas

- A interface foi verificada por testes de fiação com um Flet simulado; a renderização real no navegador deve ser conferida manualmente.
- O Deep Focus não impede fechar ou recarregar a aba do navegador; isso encerra a sessão e os cronômetros em andamento são perdidos (o tempo já acumulado é salvo).
- O texto do bloco de leitura não é salvo.
- Detecção de conflito de horário é feita antes de gravar; duas abas do mesmo usuário gravando no mesmo instante poderiam, em teoria, criar um conflito.
- O Flet muda sua API entre versões; o projeto foi escrito para a 0.28.3.

## Melhorias futuras

Recuperação de senha, tema claro, salvar anotações, exportar estatísticas, metas por matéria e testes de interface automatizados no navegador.

## Informações acadêmicas

- **Autor:** Pedro Henrique Monteiro Bulhões do Nascimento
- **Curso:** Análise e Desenvolvimento de Sistemas (ADS)
- **Instituição:** CEUB
- **Projeto:** Livro Azul

## Licença

Não definida.
