# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["mlx-lm==0.32.2", "mlx==0.33.0"]
# ///
"""Test 1: does a calculator help raw Qwen3-8B on the dataset2 dev questions? No training.

    uv run test1.py [number of questions]

plain     the benchmark prompt
calc      worked examples, and code fills in every <calc>...</calc>
calc_off  the same prompt, but the model has to write the results itself (control)
"""
import sys

from common import dev_questions, load_model, run

if __name__ == "__main__":
    questions = dev_questions()[:int(sys.argv[1]) if len(sys.argv) > 1 else None]
    model, tokenizer = load_model()
    run(model, tokenizer, "raw_calc", questions, "calc", True)
    run(model, tokenizer, "raw_plain", questions, "plain", False)
    run(model, tokenizer, "raw_calc_off", questions, "calc", False)
