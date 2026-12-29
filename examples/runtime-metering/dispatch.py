"""Use the Dify converter and runtime. Stop at the daemon transport boundary."""

import json
import sys
from types import SimpleNamespace
from unittest.mock import patch

from core.app.app_config.easy_ui_based_app.model_config.converter import (
    ModelConfigConverter,
)
from core.provider_manager import ProviderManager
from graphon.model_runtime.entities.message_entities import UserPromptMessage


class Capture(Exception):
    pass


def dispatch(item):
    config = SimpleNamespace(
        tenant_id="lab", model=SimpleNamespace(provider="openai", model="demo")
    )

    # Skip provider discovery/DB, but keep the actual runtime bound by the converter.
    def capture_bundle(manager, **kwargs):
        raise Capture(manager._model_runtime)

    with patch.object(ProviderManager, "get_provider_model_bundle", capture_bundle):
        try:
            ModelConfigConverter.convert(config, user_id=item["end_user_id"])
        except Capture as captured:
            runtime = captured.args[0]

    frames = []

    def transport(**kwargs):
        frames.append(kwargs["data"])
        return iter(())

    with (
        patch.object(
            runtime.client, "_request_with_plugin_daemon_response_stream", transport
        ),
        patch(
            "core.plugin.impl.model_runtime.normalize_non_stream_runtime_result",
            side_effect=lambda **kw: list(kw["result"]),
        ),
    ):
        runtime.invoke_llm(
            provider="langgenius/litellm/litellm",
            model="demo",
            credentials=item["credentials"],
            model_parameters={},
            prompt_messages=[UserPromptMessage(content="hello")],
            tools=None,
            stop=None,
            stream=False,
            request_metadata={"app_id": item["app_id"]},
        )
    (frame,) = frames
    return frame


for line in sys.stdin:
    print("LAB:" + json.dumps(dispatch(json.loads(line))), flush=True)
