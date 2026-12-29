"""Subprocess in the official LiteLLM plugin's own environment. Emulate daemon framing."""

import json
import sys
from types import SimpleNamespace

from dify_plugin.core.entities.plugin.request import ModelInvokeLLMRequest
from dify_plugin.core.plugin_executor import PluginExecutor
from dify_plugin.errors.model import InvokeError
from models.llm.llm import LiteLLMLargeLanguageModel

model = LiteLLMLargeLanguageModel(model_schemas=[])
executor = PluginExecutor(None, SimpleNamespace(get_model_instance=lambda *args: model))
for line in sys.stdin:
    frame = json.loads(line)
    request = ModelInvokeLLMRequest(**frame["data"], user_id=frame.get("user_id", ""))
    session = SimpleNamespace(app_id=frame.get("app_id"))
    try:
        result = list(executor.invoke_llm(session, request))
        assert result
        print("LAB:" + json.dumps("ok"), flush=True)
    except InvokeError:
        print("LAB:" + json.dumps("rejected"), flush=True)
