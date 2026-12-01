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
        import torch
        # Supplied local model only. No automatic download or fine-tuning.
        ids = self.encode(bundle)
        device = self.model.get_input_embeddings().weight.device
        inputs = torch.tensor([ids], device=device)
        with torch.inference_mode():
            generated = self.model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                                            do_sample=False, max_new_tokens=self.max_new_tokens)
        return self.tokenizer.decode(generated[0, len(ids):], skip_special_tokens=True)


class FlatTransformersAdapter(TransformersAdapter):
    """Flat-v1 wire with identical prompt for measurement and generation."""
    from .flat_protocol import WIRE as wire_format

    def encode(self, bundle):
        from .flat_protocol import flat_messages
        return self.tokenizer.apply_chat_template(flat_messages(bundle), tokenize=True, add_generation_prompt=True)
