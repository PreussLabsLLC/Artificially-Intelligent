"""Lazy, shared offline MLX inference for the casting room."""
import json
import os
from time import monotonic

DEFAULT = "mlx-community/gemma-4-E2B-it-4bit"


class MLX:
    def __init__(self, log, seed=42):
        os.environ["HF_HUB_OFFLINE"] = "1"
        import mlx.core as mx
        mx.random.seed(seed)
        self.models = {}
        self.log = log

    def generate(self, agent, system, history, context, options):
        import mlx.core as mx
        from mlx_lm import load, stream_generate
        from mlx_lm.sample_utils import make_sampler

        name = options.model
        if name not in self.models:
            self.models[name] = load(name)
        model, tokenizer = self.models[name]
        messages = [{"role": "system", "content": system}, *history,
                    {"role": "user", "content": context}]
        prompt = tokenizer.apply_chat_template(messages, tokenize=True,
                                               add_generation_prompt=True, enable_thinking=False)
        start = monotonic()
        first = None
        raw = ""
        for part in stream_generate(model, tokenizer, prompt=prompt, max_tokens=options.tokens,
                                    sampler=make_sampler(temp=options.temperature)):
            first = first or monotonic() - start
            raw += part.text
            if monotonic() - start > options.timeout:
                raise TimeoutError(agent)
        entry = dict(agent=agent, model=name, context=context, raw=raw, first=first,
                     seconds=monotonic()-start, tokens_per_second=part.generation_tps,
                     peak_gb=mx.get_peak_memory()/1e9)
        if self.log is None:
            return raw
        with self.log.open("a") as out:
            print(json.dumps(entry, ensure_ascii=False), file=out)
        return raw
