# qlora-slang-to-sql

Fine-tuning `Qwen/Qwen2.5-1.5B-Instruct` with 4-bit QLoRA (`r=16`, `alpha=32`) to translate rushed Polish/English logistics slang (e.g. *martwe konta*, *porzucone koszyki*, *paczki w plecy*) into executable SQLite queries.

Trained adapter on HuggingFace: [`Mimical/qwen2.5-1.5b-slang-to-sql`](https://huggingface.co/Mimical/qwen2.5-1.5b-slang-to-sql)

## Results (20 held-out queries)

| Metric | Base (`Qwen2.5-1.5B`) | QLoRA (`r=16, alpha=32`) |
| --- | --- | --- |
| Valid SQL | 65.0% | **95.0%** |
| No Schema Hallucinations | 70.0% | **95.0%** |
| Exact Execution Match | 10.0% | **35.0%** |

![Benchmark](assets/benchmark_comparison.png)

![Training Loss](assets/training_loss.png)

## Process

1. **Dataset + SQLite validation** (`src/generate_dataset.py`): generates slang-to-SQL pairs via DeepSeek API and keeps only queries that execute against `data/schema.sql`, splitting into `data/train.jsonl` (379 rows) and `data/eval_20.jsonl` (20 rows).
2. **QLoRA training** (`configs/qlora.yaml` + `notebooks/qlora_slang_to_sql.ipynb`): 4-bit NF4 quantization, LoRA rank `r=16`, `alpha=32`, trained with `SFTTrainer` on Colab T4.
3. **Evaluation** (`notebooks/qlora_slang_to_sql.ipynb`): executes generated SQL from both base and tuned models against an in-memory `sqlite3` database.

## Setup (uv)

Generate the dataset locally (CPU):

```bash
cp .env.example .env
# add DEEPSEEK_API_KEY
uv sync
uv run python src/generate_dataset.py
```

Train and evaluate on GPU (Google Colab T4):

- Open `notebooks/qlora_slang_to_sql.ipynb` in Colab with T4 GPU enabled and run all cells.
