"""Teaches a small open model to play, by imitation: the model learns from solved cases of the
rule agent, one step at a time. Used by notebooks/train_analyst.ipynb.

Needs a GPU for real use:  pip install "trl>=1.0" peft transformers accelerate datasets"""

from __future__ import annotations

import json
import random

from .agents import SYSTEM, compact, veteran
from .case import LEVELS, Settings
from .episode import Episode

KEEP = 4  # past messages in every example; must match llm_agent(keep=...) when testing
SPACE = "train"  # training seeds never overlap the public benchmark, the dataset or the hidden cases


def examples(cases: int = 300, start: int = 0, levels: tuple[str, ...] = tuple(LEVELS), clip: int = 7000) -> list[dict]:
    """[{"messages": [...]}], one per step of each solved case. The last message is the step to learn."""
    out = []
    for i in range(start, start + cases):
        ep = Episode.start(Settings(seed=i, level=levels[i % len(levels)], space=SPACE))
        first = ep.act("brief", {})
        head = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "Case: " + json.dumps(first["brief"], ensure_ascii=False) + f"\nSteps: {first['steps_left']}. Start."}]
        past: list[dict] = []
        steps: list[dict] = []

        def act(tool: str, args: dict, ep=ep, head=head, past=past, steps=steps) -> dict:
            call = {"role": "assistant", "content": json.dumps({"tool": tool, "args": {k: v for k, v in args.items() if v not in ("", None, [])}}, ensure_ascii=False)}
            steps.append({"messages": [*head, *past[-KEEP:], call]})
            answer = ep.act(tool, args)
            past.extend([call, {"role": "user", "content": compact(answer)[:clip]}])
            return answer

        veteran(act, random.Random(i))
        if ep.result and ep.result["solved"]:
            out += steps
    return out


def train(model_name: str, rows: list[dict], out_dir: str = "logkotwal-model", epochs: float = 1.0, batch: int = 1, max_length: int = 6000, lora: bool = True, **extra):
    """Fine-tunes with TRL's SFTTrainer. Returns (model, tokenizer)."""
    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    peft_config = None
    if lora:
        from peft import LoraConfig
        peft_config = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")
    settings = {"output_dir": out_dir, "num_train_epochs": epochs, "per_device_train_batch_size": batch, "gradient_accumulation_steps": 8, "learning_rate": 2e-4 if lora else 2e-5, "max_length": max_length, "logging_steps": 10, "save_strategy": "no", "report_to": "none", "gradient_checkpointing": True, **extra}
    data = Dataset.from_list([{"prompt": r["messages"][:-1], "completion": r["messages"][-1:]} for r in rows]).shuffle(seed=7)
    trainer = SFTTrainer(model=model_name, args=SFTConfig(**settings), train_dataset=data, peft_config=peft_config)
    trainer.train()
    trainer.save_model(out_dir)
    return trainer.model, trainer.processing_class


def local_chat(model, tokenizer, max_new_tokens: int = 300):
    """A chat function for llm_agent that runs a loaded model."""
    import torch

    def chat(messages: list[dict]) -> str:
        enc = tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(model.device)
        with torch.no_grad():
            got = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id)
        return tokenizer.decode(got[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)

    return chat
