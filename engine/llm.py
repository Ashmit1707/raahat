"""Where the LLM is reached. One call, the same for every provider: ask(provider, model, price, prompt, text) -> (reply, tokens in, tokens out).

RAAHAT_PROVIDER   key is read from           default model
bedrock           AWS_BEARER_TOKEN_BEDROCK   zai.glm-4.7-flash        (the default: inside AWS, Sydney)
openrouter        OPENROUTER_API_KEY         z-ai/glm-4.7-flash
gemini            GEMINI_API_KEY             gemini-2.5-flash-lite    (on Google's free tier, messages may be used to improve its products)
anthropic         ANTHROPIC_API_KEY          claude-haiku-5-5         (pip install anthropic; a sign-in with `ant auth login` works too)

RAAHAT_MODEL picks another model. One that is not in PRICE also needs RAAHAT_PRICE="dollars in,dollars out" per million tokens, or nothing is
sent: without a price the spending limit would mean nothing."""
import json
import os
import urllib.error
import urllib.request

URL = {"bedrock": "https://bedrock-mantle.ap-southeast-2.api.aws/v1/chat/completions",
       "openrouter": "https://openrouter.ai/api/v1/chat/completions",
       "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"}
KEY = {"bedrock": "AWS_BEARER_TOKEN_BEDROCK", "openrouter": "OPENROUTER_API_KEY", "gemini": "GEMINI_API_KEY"}
# US dollars per million tokens (in, out), from each provider's price list, 18 and 19 December 2026. The first of each is the default
PRICE = {
    "bedrock": {"zai.glm-4.7-flash": (0.07, 0.41), "google.gemma-3-12b-it": (0.0927, 0.2987), "google.gemma-3-27b-it": (0.2369, 0.3914),
                "openai.gpt-oss-20b": (0.0721, 0.309), "openai.gpt-oss-120b": (0.1545, 0.618),
                "qwen.qwen3-next-80b-a3b-instruct": (0.1442, 1.236), "qwen.qwen3-235b-a22b-2507": (0.2266, 0.9064),
                "mistral.ministral-3-8b-instruct": (0.1545, 0.1545)},
    "openrouter": {"z-ai/glm-4.7-flash": (0.07, 0.41), "openai/gpt-oss-20b": (0.05, 0.2), "anthropic/claude-haiku-5.5": (0.1, 0.5),
                   "google/gemini-2.5-flash-lite": (0.1, 0.4)},
    "gemini": {"gemini-2.5-flash-lite": (0.1, 0.4), "gemini-3.5-flash-lite": (0.3, 2.5)},
    "anthropic": {"claude-haiku-5-5": (0.1, 0.5)}}
MAX_OUT = 1000          # some models think before they answer, and that counts as output
TIMEOUT = 30


def choose():
    """(provider, model, price) from the settings. Raises RuntimeError if they do not fit together."""
    provider = os.environ.get("RAAHAT_PROVIDER") or "bedrock"
    if provider not in PRICE:
        raise RuntimeError(f"RAAHAT_PROVIDER is {provider}: use one of {', '.join(PRICE)}")
    model = os.environ.get("RAAHAT_MODEL") or next(iter(PRICE[provider]))
    price = PRICE[provider].get(model)
    if own := os.environ.get("RAAHAT_PRICE"):
        try:
            price = tuple(float(x) for x in own.split(","))
        except ValueError:
            price = ()
        if len(price) != 2 or not all(0 < x < 1000 for x in price):
            raise RuntimeError('RAAHAT_PRICE must be two numbers such as "0.1,0.4"')
    if not price:
        raise RuntimeError(f"no price for {model} at {provider}: set RAAHAT_PRICE")
    if provider in KEY and not os.environ.get(KEY[provider]):
        raise RuntimeError(f"no key: {KEY[provider]} is not set")
    return provider, model, price


def body(provider, model, price, prompt, text):
    """What is sent to the three providers that speak OpenAI's format."""
    b = {"model": model, "max_tokens": MAX_OUT, "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": text}]}
    if "claude" not in model:                           # Claude accepts no temperature
        b["temperature"] = 0
    if provider == "openrouter":                        # never dearer than we count, never to a company that keeps the messages
        b["provider"] = {"max_price": {"prompt": price[0], "completion": price[1]}, "data_collection": "deny"}
        b["reasoning"] = {"effort": "low"}
    elif provider == "gemini":
        b["reasoning_effort"] = "none" if "2.5" in model else "low"     # newer ones cannot switch it off
    elif "gpt-oss" in model:
        b["reasoning_effort"] = "low"
    return b


def ask(provider, model, price, prompt, text):
    if provider == "anthropic":
        return _anthropic(model, prompt, text)
    request = urllib.request.Request(URL[provider], json.dumps(body(provider, model, price, prompt, text)).encode(),
                                     {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ[KEY[provider]]})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as r:
        d = json.load(r)
    used = d["usage"]                                   # Gemini may leave its thinking out of completion_tokens, but not out of the total
    out = max(used["completion_tokens"], used.get("total_tokens", 0) - used["prompt_tokens"])
    return d["choices"][0]["message"]["content"] or "", used["prompt_tokens"], out


def _anthropic(model, prompt, text):
    import anthropic                                    # only needed here
    client = anthropic.Anthropic(max_retries=0, timeout=TIMEOUT)        # a retry could be billed twice
    r = client.messages.create(model=model, max_tokens=MAX_OUT, system=prompt, output_config={"effort": "low"},
                               messages=[{"role": "user", "content": text}])
    return "".join(b.text for b in r.content if b.type == "text"), r.usage.input_tokens, r.usage.output_tokens


def not_billed(e):
    """True if the LLM surely did not run."""
    if isinstance(e, urllib.error.HTTPError):
        return e.code < 500
    if isinstance(e, urllib.error.URLError):
        return not isinstance(e.reason, TimeoutError)
    if type(e).__module__.startswith("anthropic"):
        return 400 <= getattr(e, "status_code", 500) < 500
    return isinstance(e, ModuleNotFoundError) or isinstance(e, TypeError) and "authentication" in str(e)
