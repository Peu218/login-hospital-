DAYS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
WEEKDAY_ABBR = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")
SHIFTS = ("Manhã", "Tarde", "Noite")
AUTO_SHIFTS = SHIFTS + ("Tarde + Noite",)
SLOTS = {
    "Manhã": (("08:00", "09:30"), ("10:00", "11:30")),
    "Tarde": (("14:00", "15:30"), ("16:00", "17:30")),
    "Noite": (("19:00", "20:30"), ("21:00", "22:30")),
}
GOALS = ("Concurso Público", "Faculdade", "ENEM / Vestibular", "Pós-graduação", "OAB / Residência")
DEFAULT_SUBJECTS = (
    "Português", "Raciocínio Lógico", "Direito Constitucional",
    "Informática", "Matemática", "Redação",
)

MODE_FOCUS = "foco"
MODE_SHORT = "curta"
MODE_LONG = "longa"
MODE_LABEL = {MODE_FOCUS: "FOCO", MODE_SHORT: "PAUSA CURTA", MODE_LONG: "PAUSA LONGA"}

KIND_POMODORO = "pomodoro"
KIND_READING = "leitura"
KIND_DISTRACTION = "distracao"
KINDS = (KIND_POMODORO, KIND_READING, KIND_DISTRACTION)

DEFAULT_DAILY_GOAL_MIN = 120
MIN_DAILY_GOAL_MIN = 30
MAX_DAILY_GOAL_MIN = 480


def shift_for(start):
    hour = int(start[:2])
    if hour < 12:
        return "Manhã"
    if hour < 18:
        return "Tarde"
    return "Noite"
