# Model Limitations (`docs/MODEL_LIMITATIONS.md`)

- `bharatgenai/Patram1.5-7B` is a gated 7B-parameter VLM (~14–16 GB VRAM in `bfloat16`/`float16`).
- On the local development machine (`torch 2.11.0+cpu`, `NVIDIA GeForce RTX 3050 6GB Laptop GPU`, no `HF_TOKEN`), live local inference is not viable and fails honestly with `PatramAccessError` / `PATRAM_UNAVAILABLE`.
- Production/live inference requires a >=16 GB VRAM GPU (e.g., L4/A10G/A100 running `vllm serve "bharatgenai/Patram1.5-7B"`) with `HF_TOKEN` configured.

