from llm import minimize


def test_private_data_not_sent():
    messages = [
        {"role": "system", "content": "Rules\nAge 30, weight 80 kg\nHealth limits: knee\nPlan"},
        {"role": "user", "content": "my knee pain"},
        {"role": "assistant", "content": "see a doctor"},
        {"role": "user", "content": "dinner?"},
    ]
    sent = minimize(messages, lambda text: "pain" in text)
    assert sent[0]["content"] == "Rules\nPlan"
    assert [m["content"] for m in sent[1:]] == ["dinner?"]