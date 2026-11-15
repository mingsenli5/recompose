"""Feature 9: the real Gemini, behind our own small Chat (gemini_planner.py), so tests can use a fake.

Our code runs the tools (the library's automatic tool calling is switched off), the final answer has a
fixed shape (GeminiAnswer, given to Gemini as the reply's shape), and every reply is checked for being
cut off. Any failure to reach Gemini (busy, timeout, wrong key) becomes GeminiUnavailable, so the app can
say so honestly. Reads GEMINI_API_KEY from the environment (.env); the key never appears in the code.
"""

import httpx
from google import genai
from google.genai import types

from backend.gemini_planner import GeminiAnswer, Reply
from backend.planner_tools import DECLARATIONS, SCORE_LIMIT

MODEL = "gemini-3.5-flash"  # passed the risk tests (feature 2, and feature 9 step 1); change it here only
TIMEOUT_MS = 60_000  # give up on one Gemini request after a minute
MAX_OUTPUT_TOKENS = 8192  # generous: thinking counts towards it

INSTRUCTIONS = f"""You plan accessible days out in Durham for one disabled person. Their access profile and the
venue nearest where they start are given; their request follows.

You only CHOOSE: which venues (by id), and in what order. Our code works out the routes, the score,
distances, slopes and times, and shows them to the user.
- Use only venue ids returned by find_venues (or the venue named as nearest the start).
- Use score_plan to compare plans (at most {SCORE_LIMIT} times) and choose the one with the higher score.
  If two score the same, prefer venues that are known (not "not known").
- If the plan you choose scores low, you may suggest up to 2 better plans in "alternatives" (venue ids
  in order). Code keeps them only if it scores them higher.
- "message": one or two short, plain sentences for the user. Never state distances, slopes, times taken,
  scores or phone numbers: the app shows those from our data.

When you can't do what was asked, answer kind "dont_know" with dont_know: what you can't do ("cant"), why
("why"), and the closest thing we can offer ("closest"):
- case "not_on_our_list": a place find_venues doesn't return. Put checked venues of a similar kind in
  venue_ids as the closest thing.
- case "outside_area": somewhere outside Durham city centre ("outside the area we cover").
- case "live_information": e.g. whether a lift works today or how busy it is. We can't know that; it's
  worth phoning ahead. Put the venues it's about in venue_ids (the app adds their phone numbers).
- case "legal_or_medical": out of scope; say so briefly and point to the right kind of help.
When the request is unclear, answer kind "question" with ONE short question in "message", instead of guessing."""


class GeminiUnavailable(Exception):
    """Gemini couldn't be reached or didn't answer (busy, timeout, wrong or missing key)."""


def to_reply(response: types.GenerateContentResponse) -> Reply:
    """Gemini's reply in our own words: tool calls, or the answer, and whether it finished."""
    candidate = response.candidates[0] if response.candidates else None
    parts = (candidate.content.parts or []) if candidate and candidate.content else []
    calls = [(p.function_call.name, dict(p.function_call.args or {})) for p in parts if p.function_call]
    text = "".join(p.text for p in parts if p.text) or None
    finished = candidate is not None and candidate.finish_reason == types.FinishReason.STOP
    return Reply(tool_calls=calls, text=None if calls else text, finished=finished)


class GeminiChat:
    """One conversation with Gemini for one request."""

    def __init__(self):
        try:
            self.client = genai.Client(http_options=types.HttpOptions(timeout=TIMEOUT_MS))
        except ValueError as error:  # no GEMINI_API_KEY
            raise GeminiUnavailable(str(error)) from error
        self.contents: list[types.Content] = []
        self.config = types.GenerateContentConfig(
            system_instruction=INSTRUCTIONS,
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(name=d["name"], description=d["description"],
                                          parameters_json_schema=d["parameters"]) for d in DECLARATIONS])],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            response_mime_type="application/json",
            response_json_schema=GeminiAnswer.model_json_schema(),
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )

    def send(self, text: str | None = None, tool_results: list[tuple[str, dict]] | None = None) -> Reply:
        if text is not None:
            parts = [types.Part.from_text(text=text)]
        else:
            parts = [types.Part.from_function_response(name=name, response=result) for name, result in tool_results]
        # role "user" for tool results too: the API refused "tool" (feature 9 risk test)
        self.contents.append(types.Content(role="user", parts=parts))
        try:
            response = self.client.models.generate_content(model=MODEL, contents=self.contents, config=self.config)
        except (genai.errors.APIError, httpx.HTTPError) as error:
            raise GeminiUnavailable(str(error)[:200]) from error
        if response.candidates and response.candidates[0].content:
            self.contents.append(response.candidates[0].content)
        return to_reply(response)
