"""Optional local Transformers bridge; importing this file does not load a model."""
from .protocol import messages
from .store import require


class TransformersAdapter:
    unit = "tokens"

    def __init__(self, model, tokenizer, *, max_new_tokens=512):
        require(type(max_new_tokens) is int and 1 <= max_new_tokens <= 1024, "invalid generation limit")
        self.model, self.tokenizer = model, tokenizer
        self.max_new_tokens = max_new_tokens

    def encode(self, bundle):
        return self.tokenizer.apply_chat_template(messages(bundle), tokenize=True, add_generation_prompt=True)

    def measure(self, bundle):
        return len(self.encode(bundle))

    def measure_output(self, text):
        return len(self.tokenizer.encode(text, add_special_tokens=False))

    def generate(self, bundle):
        return self._generate_ids(self.encode(bundle))

    def _generate_ids(self, ids):
        import torch
        # Supplied local model only. No automatic download or fine-tuning.
        device = self.model.get_input_embeddings().weight.device
        inputs = torch.tensor([ids], device=device)
        with torch.inference_mode():
            generated = self.model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                                            do_sample=False, max_new_tokens=self.max_new_tokens)
        return self.tokenizer.decode(generated[0, len(ids):], skip_special_tokens=True)

    def observe(self, source, *, elapsed, measurement=None, prediction_id=None, input_budget=2048):
        """Explicit operator-invoked observation call, separate from dialogue budgets.

        Source only, never affect hints. No automatic scoring or tool execution.
        The caller supplies independent measurements and controls invocation.
        """
        from .observation import observation_messages, parse_observation, ObservedTurn, Measurement
        require(type(input_budget) is int and 1 <= input_budget <= 262144, "invalid observation input budget")
        require(measurement is None or isinstance(measurement, Measurement), "independent measurement required")
        ids = self.tokenizer.apply_chat_template(observation_messages(source), tokenize=True, add_generation_prompt=True)
        require(len(ids) <= input_budget, "observation input budget exceeded")
        raw = self._generate_ids(ids)
        require(self.measure_output(raw) <= self.max_new_tokens, "observation output budget exceeded")
        parse_observation(raw, source)
        return ObservedTurn(raw, elapsed, measurement, prediction_id)


class FlatTransformersAdapter(TransformersAdapter):
    """Flat-v1 wire with identical prompt for measurement and generation."""
    from .flat_protocol import WIRE as wire_format

    def encode(self, bundle):
        from .flat_protocol import flat_messages
        return self.tokenizer.apply_chat_template(flat_messages(bundle), tokenize=True, add_generation_prompt=True)
