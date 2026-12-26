"""`in an` / `in ấn` and `ai` (who) / `AI`: a word of the other language is no Task hint keyword, with and without
Vietnamese diacritics; the hints that were right stay right (`rules.hint_homographs`)."""
from __future__ import annotations

import pytest

from uxui_cli.frameworkdata import open_bundled_runtime
from uxui_cli.rules import TaskHintTable, load_task_hints, match_task_hint


@pytest.fixture(scope="module")
def table() -> TaskHintTable:
    return load_task_hints(open_bundled_runtime())


@pytest.mark.parametrize("task", [
    "Improve error in an order screen", "Show an error message in an app dialog", "Put it in an SVG icon", "wait in an hour",
    "IMPROVE ERROR IN AN ORDER SCREEN",
])
def test_english_in_an_is_not_print(table: TaskHintTable, task: str) -> None:
    assert "print" not in match_task_hint(task, table).groups


@pytest.mark.parametrize("task", [
    "in ấn hóa đơn", "Trang in ấn", "in ấn ấn phẩm", "in an hoa don", "trang in an", "in an anh san pham", "IN AN HOA DON",
    "bản in", "ban in hoa don", "print an invoice",
])
def test_print_hints_stay(table: TaskHintTable, task: str) -> None:
    assert "print" in match_task_hint(task, table).groups


@pytest.mark.parametrize("task", [
    "Hiển thị ai đã sửa đơn hàng gần nhất", "Hien thi ai da sua don hang gan nhat", "ai có quyền xóa", "ai co quyen xoa",
    "người duyệt là ai", "HIỂN THỊ AI ĐÃ SỬA",
])
def test_vietnamese_who_is_not_ai(table: TaskHintTable, task: str) -> None:
    assert "ai" not in match_task_hint(task, table).keywords


@pytest.mark.parametrize("task", [
    "AI", "ai", "AI chatbot answers", "ai answers panel", "giao diện ai", "trợ lý AI đã trả lời", "AI có trích nguồn",
    "ai co-pilot panel", "ai can answer",
])
def test_ai_hints_stay(table: TaskHintTable, task: str) -> None:
    assert "ai" in match_task_hint(task, table).keywords


@pytest.mark.parametrize(("task", "group"), [
    ("chat", "messaging"), ("mobile chat", "messaging"), ("select", "choice"), ("date", "choice"), ("keyboard focus", "accessibility"),
    ("mobile", "responsive"), ("điện thoại", "responsive"), ("dien thoai", "responsive"), ("add a date range to the report", "choice"),
    ("copilot", "ai"), ("realtime", "realtime"), ("a chat panel beside the order", "messaging"),
])
def test_an_everyday_word_is_a_hint_when_it_stands_alone(table: TaskHintTable, task: str, group: str) -> None:
    assert group in match_task_hint(task, table).groups


@pytest.mark.parametrize("task", [
    "store the chat history in Redis", "speed up a slow SELECT query", "add a date column to orders", "send the phone number to the queue",
    "focus on the billing worker", "thêm cột số điện thoại vào cơ sở dữ liệu",
])
def test_an_everyday_word_inside_a_sentence_is_none(table: TaskHintTable, task: str) -> None:
    assert match_task_hint(task, table).keywords == ()
