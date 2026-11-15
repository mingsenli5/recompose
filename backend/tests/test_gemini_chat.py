"""Tests for gemini_chat.py: turning Gemini's replies into our own Reply. Replies are built by hand
with Google's own classes (FAKE: no request is sent), so no key or internet is needed."""

from google.genai import types

from backend.gemini_chat import make_config, to_reply


def response(*parts: types.Part, finish=types.FinishReason.STOP) -> types.GenerateContentResponse:
    """FAKE: a reply as Gemini would send it."""
    return types.GenerateContentResponse(candidates=[types.Candidate(
        content=types.Content(role="model", parts=list(parts)), finish_reason=finish)])


def test_a_tool_call_becomes_a_tool_call():
    call = types.Part(function_call=types.FunctionCall(name="find_venues", args={"type": "cafe"}))
    reply = to_reply(response(call))
    assert reply.tool_calls == [("find_venues", {"type": "cafe"})]
    assert reply.finished


def test_an_answer_becomes_text():
    reply = to_reply(response(types.Part(text='{"kind": "question"}')))
    assert reply.tool_calls == [] and reply.text == '{"kind": "question"}' and reply.finished


def test_a_cut_off_reply_is_marked_not_finished():
    reply = to_reply(response(types.Part(text='{"kind": "pl'), finish=types.FinishReason.MAX_TOKENS))
    assert not reply.finished


def test_a_reply_with_nothing_in_it_is_marked_not_finished():
    assert not to_reply(types.GenerateContentResponse(candidates=[])).finished


def test_told_to_answer_now_gemini_gets_no_tools_to_call():
    assert make_config(must_answer=True).tool_config.function_calling_config.mode == types.FunctionCallingConfigMode.NONE
    assert make_config(must_answer=False).tool_config is None
