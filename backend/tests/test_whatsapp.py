from __future__ import annotations


def test_whatsapp_imports():
    from app.services.whatsapp.client import WhatsAppClient
    from app.services.whatsapp.templates import WhatsAppTemplates
    from app.services.whatsapp.bridge import WhatsAppBridge
    assert True


def test_templates_have_all_languages():
    from app.services.whatsapp.templates import WhatsAppTemplates
    langs = ["en", "hi", "ta", "te", "bn", "mr"]
    for lang in langs:
        msg = WhatsAppTemplates.welcome_message("Test", lang)
        assert len(msg["header"]) > 0
        assert len(msg["body"]) > 0

        for lang in langs:
            em = WhatsAppTemplates.emergency_message(lang)
            assert len(em) > 50


def test_templates_disclaimer():
    from app.services.whatsapp.templates import WhatsAppTemplates
    d = WhatsAppTemplates.disclaimer("hi")
    assert len(d) > 0
    assert "शैक्षिक" in d or "डॉक्टर" in d


def test_whatsapp_client_demo():
    from app.config import Settings
    from app.services.whatsapp.client import WhatsAppClient

    settings = Settings()
    client = WhatsAppClient(settings)
    assert client.ready is False

    result = client.verify_webhook("subscribe", "wrong_token", "123")
    assert result == (False, "")

    result_ok = client.verify_webhook("subscribe", "abdm_copilot_verify_token", "42")
    assert result_ok == (True, "42")
