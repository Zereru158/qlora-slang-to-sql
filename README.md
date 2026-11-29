# qlora-slang-to-sql

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Zereru158/qlora-slang-to-sql/blob/main/notebooks/qlora_slang_to_sql.ipynb)

Fine-tuning `Qwen/Qwen2.5-1.5B-Instruct` with 4-bit QLoRA (`r=16`, `alpha=32`) to turn messy Polish/English logistics slang into SQLite queries.

Adapter weights: [`Mimical/qwen2.5-1.5b-slang-to-sql`](https://huggingface.co/Mimical/qwen2.5-1.5b-slang-to-sql)

## Results (20 test queries)

| Metric | Base | QLoRA |
| --- | --- | --- |
| Valid SQL | 65.0% | **95.0%** |
| No Schema Hallucinations | 70.0% | **95.0%** |
| Exact Execution Match | 10.0% | **35.0%** |

![Benchmark](assets/benchmark_comparison.png)

![Training Loss](assets/training_loss.png)

## How to run

Dataset generation (needs `DEEPSEEK_API_KEY` in `.env`, filters out broken SQL via `sqlite3`):

```bash
cp .env.example .env
uv sync
uv run python src/generate_dataset.py
```

Training and eval (Colab T4):

- Open `notebooks/qlora_slang_to_sql.ipynb` with GPU enabled and run all cells.
- Config is in `configs/qlora.yaml`, schema in `data/schema.sql`.
