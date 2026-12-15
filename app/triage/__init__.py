"""Модуль FR-08. Реєструє алгоритми сервісу: base (у service.py) і agent."""
from app.triage.agent import run_agent
from app.triage.service import ALGORITHMS

ALGORITHMS["agent"] = run_agent
