# Пример задачи для скиллового бенчмарка: HR Offboarding Report

## Что это

Самодостаточный пример задачи для бенчмарка агентских скиллов
в формате **SkillsBench**. Тема — IT-автоматизация в HR-департаменте:
генерация offboarding-пакета с расчётом final pay, severance и COBRA.

## Структура

```
hr-offboarding-report/
├── instruction.md              ← задание для агента (human-written)
├── task.toml                   ← метаданные, таймауты, привязка скиллов
│
├── environment/
│   ├── Dockerfile              ← контейнер с зависимостями
│   ├── data/                   ← входные данные задачи
│   │   ├── employees.csv       ← реестр увольняемых сотрудников
│   │   ├── benefits.json       ← текущие бенефиты сотрудников
│   │   └── company_policy.md   ← внутренняя политика компании
│   └── skills/                 ← скиллы, доступные агенту
│       └── hr-offboarding-report/
│           ├── SKILL.md        ← процедурные инструкции (Level 2)
│           ├── references/     ← детальная документация (Level 3)
│           │   └── offboarding-checklist.md
│           ├── scripts/        ← исполняемый код
│           │   └── validate_report.py
│           └── assets/         ← шаблоны
│               └── report_template.md
│
├── solution/
│   └── solve.sh                ← oracle-решение (100% pass rate)
│
└── tests/
    ├── test.sh                 ← запуск pytest
    └── test_outputs.py         ← детерминистические проверки
```

## Три режима оценки

Задача запускается в трёх условиях, чтобы измерить эффект скилла:

| Условие            | Что получает агент                      | Что измеряем                        |
|---------------------|-----------------------------------------|-------------------------------------|
| **No Skills**       | Только `instruction.md` + данные        | Базовая способность агента          |
| **With Skills**     | `instruction.md` + данные + скиллы      | Эффект скиллов (+Δpp)               |
| **Self-Generated**  | `instruction.md` + данные + промпт      | Может ли агент сам создать скилл    |

## Принципы формата

1. **instruction.md написан человеком** — не сгенерирован моделью
2. **Скиллы обобщаемы** — применимы к классу задач, не к одной конкретной
3. **Верификация детерминистическая** — pytest с программными ассертами, без LLM-as-judge
4. **Oracle проходит на 100%** — solve.sh должен пройти все тесты
5. **Задача реалистична** — отражает реальный рабочий процесс

## Как запустить

```bash
# 1. Подготовить данные (или запустить через Docker)
mkdir -p /app/data /app/output/letters
cp environment/data/* /app/data/

# 2. Запустить oracle-решение
bash solution/solve.sh

# 3. Проверить результат
pip install pytest
pytest tests/test_outputs.py -v
```
