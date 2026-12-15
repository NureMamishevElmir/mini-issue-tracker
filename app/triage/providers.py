"""Провайдери тексту: тестовий двійник і виняток «сервіс недоступний»."""
from collections import deque


class ProviderUnavailable(Exception):
    """Сервіс моделі недоступний. Сервіс перетворює на error_code=unavailable."""


class MockLLM:
    """Тестовий двійник: черга відповідей або винятків і журнал отриманих запитів.

    Кожен виклик бере наступний елемент черги. Якщо це виняток — він піднімається.
    Новий двійник створюють для кожного тесту.
    """

    def __init__(self, *responses):
        self.responses = deque(responses)
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.responses:
            raise AssertionError("Незапланований виклик провайдера")
        response = self.responses.popleft()
        if isinstance(response, Exception):
            raise response
        return response
