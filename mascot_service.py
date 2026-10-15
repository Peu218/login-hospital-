import random

MESSAGES = {
    "welcome": [
        "Oi! Eu sou o Livrinho Guia 📘 Entre ou crie sua conta e vamos estudar juntos!",
        "Bem-vindo(a)! Eu cuido do seu foco, você cuida da aprovação. 💙",
    ],
    "login_ok": [
        "Que bom te ver, {name}! Hoje é um ótimo dia para avançar. 🚀",
        "Pronto, {name}! Painel liberado. Comece pelo Pomodoro ⏱️",
    ],
    "register_ok": ["Conta criada, {name}! Sua jornada começa agora. Que tal montar o cronograma? 📅"],
    "logout": ["Até logo! Descanse a mente, amanhã tem mais. 🌙"],
    "tab_pomodoro": ["Hora do Pomodoro! Escolha o tempo de foco e aperte Iniciar. ⏱️"],
    "tab_calendar": ["Monte sua semana ou use o Gerar Automático e eu sugiro um plano. 📅"],
    "tab_stats": ["Estes números vêm só do que você realmente estudou. Constância vence! 📊"],
    "tab_reading": ["Cole o texto, estime o tempo e me avise se a distração bater. 📖"],
    "start_foco": [
        "Foco total, {name}! Celular longe e mente aqui. 💪",
        "Cronômetro rodando! {min} minutos só seus. 🎯",
    ],
    "start_pausa": ["Pausa iniciada. Beba água e alongue o corpo! 💧"],
    "resume": ["Voltamos! Continue de onde parou, {name}. 🔥"],
    "pause": ["Pausado. Respire, mas não demore muito, tá? ⏸️"],
    "reset": ["Cronômetro reiniciado. Recomeçar também é avançar! 🔄"],
    "finish_focus": [
        "PARABÉNS, {name}! 🎉 Você concluiu o {n}º pomodoro. Merece uma pausa!",
        "Missão cumprida! {n} pomodoro(s) nesta sessão. Orgulho de você! 🏆",
    ],
    "finish_break": ["Pausa encerrada! Pronto(a) para outro bloco de foco? 🚀"],
    "deep_on": [
        "Deep Focus ATIVADO 🔒 Sem pausa, sem desculpas. Eu vigio você!",
        "Modo profundo ligado! Só paramos quando chegar a 00:00. 🧠",
    ],
    "deep_blocked": [
        "Ei! 🚫 Deep Focus ativo: faltam {time}. Você consegue segurar até o fim!",
        "Nada de parar agora, {name}! Faltam só {time}. Respira e continua. 💙",
    ],
    "deep_done": ["DEEP FOCUS CONCLUÍDO! 🔓 Você é imparável, {name}! Bloqueio liberado."],
    "schedule_auto": ["Cronograma gerado! Confira os avisos de horários sem vaga, se houver. ✨"],
    "schedule_add": ["Matéria adicionada ao calendário! 📚"],
    "schedule_edit": ["Matéria atualizada! ✏️"],
    "schedule_del": ["Removido do calendário. Organização é tudo! 🗑️"],
    "schedule_clear": ["Calendário limpo. Folha em branco para recomeçar! 🧹"],
    "read_start": ["Leitura iniciada! Tempo efetivo sendo contado. 📖"],
    "procrast_start": ["Distração registrada. Vou contar esse tempo, mas volte logo! 👀"],
    "procrast_back": ["Essa! Voltou ao foco. O que importa é retomar. 👏"],
    "procrast_warn": [
        "Você já está há {min} min distraído(a). Que tal 5 minutos de foco agora? ⏳",
        "Alerta antiprocrastinação: {min} min de distração. Bora voltar ao texto! 🔔",
    ],
    "read_stop_good": ["Sessão encerrada com ótimo aproveitamento! 🌟"],
    "read_stop_bad": ["Sessão encerrada. Amanhã miramos em menos distração, combinado? 💪"],
    "goal_hit": ["META DIÁRIA BATIDA, {name}! 🏅 Referência de disciplina!"],
    "storage_error": ["Não consegui salvar seus dados agora. Vou tentar de novo em instantes. ⚠️"],
    "tip": [
        "Dica: revise o conteúdo em 24h para fixar melhor. 🧠",
        "Dica: comece pela matéria mais difícil, quando a mente está fresca. ☀️",
        "Dica: questões de provas anteriores valem ouro. 🥇",
        "Dica: durma bem — a memória se consolida no sono. 😴",
        "Lembre-se: constância > intensidade. Um pouco por dia, todo dia. 💙",
    ],
}


def pick(key, rng=random, **values):
    if key not in MESSAGES:
        raise KeyError(f"Mensagem desconhecida: {key}")
    values.setdefault("name", "estudante")
    values.setdefault("time", "00:00")
    values.setdefault("min", 0)
    values.setdefault("n", 0)
    return rng.choice(MESSAGES[key]).format(**values)
