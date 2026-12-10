import json
from pathlib import Path


def evaluate_note(note: dict) -> dict:
    note_id = note.get("note_id", "UNKNOWN")
    store_id = note.get("store_id", "UNKNOWN")
    text = (note.get("merch_note") or "").strip()

    if not text and note.get("extracted_facts"):
        facts = note["extracted_facts"]
        issue_type = note.get("issue_type", "none")
        severity = note.get("severity", "low")
        draft_task = note.get("draft_task")
        needs_human_review = bool(note.get("needs_human_review", False))
        reasons = [note["review_reason"]] if note.get("review_reason") else []
        return {
            "note_id": note_id,
            "store_id": store_id,
            "issue_type": issue_type,
            "severity": severity,
            "extracted_facts": facts,
            "draft_task": draft_task,
            "needs_human_review": needs_human_review,
            "review_reasons": reasons,
            "human_decision": "auto_approved" if not needs_human_review else "pending_human_review",
        }

    return {
        "note_id": note_id,
        "store_id": store_id,
        "issue_type": "unclear_data" if not text else "raw_note",
        "severity": "medium",
        "extracted_facts": [text] if text else ["Заметка пуста"],
        "draft_task": {
            "assignee_role": "supervisor",
            "action": f"Проверить ситуацию по точке {store_id}",
        },
        "needs_human_review": True,
        "review_reasons": ["Требуется разбор и подтверждение человеком"],
        "human_decision": "pending_human_review",
    }


def ask_human_choice() -> str:
    while True:
        choice = input("Решение человека [a = одобрить, e = изменить действие, r = отклонить]: ").strip().lower()
        if choice in ("a", "e", "r"):
            return choice
        print("Неверный ввод. Введи a, e или r.")


def main() -> None:
    here = Path(__file__).resolve().parent
    candidates = [
        here / "sample.json",
        here.parent / "data" / "sample.json",
        Path("data/sample.json"),
    ]
    path = next((p for p in candidates if p.exists()), None)

    if path is None:
        print("Не найден sample.json. Проверь, что он лежит в data/sample.json внутри проекта.")
        return

    notes = json.loads(path.read_text(encoding="utf-8"))
    reviewed_cards = []

    for note in notes:
        card = evaluate_note(note)
        print("\n" + "=" * 50)
        print(f"Заметка {card['note_id']} | Точка {card['store_id']} | Тип: {card['issue_type']} | Важность: {card['severity']}")
        print("Факты:", card["extracted_facts"])
        print("Черновик задачи:", card["draft_task"])
        print("Нужен человек (needs_human_review):", card["needs_human_review"])

        if card["needs_human_review"]:
            choice = ask_human_choice()
            if choice == "a":
                card["human_decision"] = "approved"
            elif choice == "e" and card["draft_task"]:
                new_action = input("Введи новое действие задачи: ").strip()
                if new_action:
                    card["draft_task"]["action"] = new_action
                card["human_decision"] = "edited_and_approved"
            else:
                card["human_decision"] = "rejected"

        print("Итоговый статус:", card["human_decision"])
        reviewed_cards.append(card)

    output_path = path.parent / "reviewed_output.json"
    output_path.write_text(
        json.dumps(reviewed_cards, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("\n" + "=" * 50)
    print(f"Готово! Обработано карточек: {len(reviewed_cards)}")
    print(f"Результат сохранён в: {output_path}")


if __name__ == "__main__":
    main()