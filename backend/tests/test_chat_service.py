from types import SimpleNamespace

from app.services import chat_service as chat_service_module


class EmptySupabaseQuery:
    def select(self, *_args):
        return self

    def eq(self, *_args):
        return self

    def order(self, *_args, **_kwargs):
        return self

    def execute(self):
        return SimpleNamespace(data=[])


class EmptySupabase:
    def table(self, _table_name):
        return EmptySupabaseQuery()


def test_get_sessions_includes_in_memory_sessions_when_database_is_empty(monkeypatch):
    monkeypatch.setattr(chat_service_module, "supabase", EmptySupabase())
    service = chat_service_module.ChatService()
    user_id = "4acbd4a8-277d-4c5f-9f4b-123456789abc"
    session = {
        "id": "fd195232-bcc8-46ae-9664-9c4a4b20dc09",
        "user_id": user_id,
        "title": "Photosynthesis",
        "created_at": "2026-12-04T10:00:00",
    }
    service._sessions[session["id"]] = session

    assert service.get_sessions(user_id) == [session]


def test_get_messages_merges_memory_fallback_and_sorts_chronologically(monkeypatch):
    monkeypatch.setattr(chat_service_module, "supabase", EmptySupabase())
    service = chat_service_module.ChatService()
    session_id = "fd195232-bcc8-46ae-9664-9c4a4b20dc09"
    later_message = {
        "session_id": session_id,
        "sender": "ai",
        "content": "Answer",
        "created_at": "2026-12-04T10:01:00",
    }
    earlier_message = {
        "session_id": session_id,
        "sender": "user",
        "content": "Question",
        "created_at": "2026-12-04T10:00:00",
    }
    service._messages.extend([later_message, earlier_message])

    assert service.get_messages(session_id) == [earlier_message, later_message]
