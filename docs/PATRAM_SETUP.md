# Patram 1.5 (`bharatgenai/Patram1.5-7B`) Setup & Viability Guide

## 1. Official Model Card Facts

- **Model ID**: `bharatgenai/Patram1.5-7B`
- **Task / Pipeline Tag**: `image-text-to-text` (reads page images directly without a separate OCR step; supports English and pages mixing English with another language)
- **Track & Access**: Official Hugging Face open-weight 7B model required for **Tracks 2–4** (Track 1 uses the BharatGen Playground; register/submit via HackerEarth). Gated repository (`gated: auto` on Hugging Face) requiring `HF_TOKEN` or `huggingface-cli login`.
- **Documented Transformers Loading**:
  ```python
  import torch
  from transformers import AutoModelForImageTextToText, AutoProcessor

  processor = AutoProcessor.from_pretrained("bharatgenai/Patram1.5-7B", trust_remote_code=True)
  model = AutoModelForImageTextToText.from_pretrained(
      "bharatgenai/Patram1.5-7B",
      trust_remote_code=True,
      torch_dtype=torch.bfloat16,
      device_map="auto",
  ).eval()
  ```
- **Documented vLLM Serving**:
  ```bash
  pip install vllm
  vllm serve "bharatgenai/Patram1.5-7B"
  ```

## 2. Local Hardware Viability Assessment

On the current development workstation:
- **GPU**: NVIDIA GeForce RTX 3050 Laptop GPU (`6144 MiB` / `6 GB` VRAM).
- **PyTorch**: `2.11.0+cpu` (`torch.cuda.is_available() == False`).
- **Verdict**: **Local full-precision (`bfloat16`) execution of `bharatgenai/Patram1.5-7B` is not viable on a 6 GB VRAM GPU** — per organizer and model-card guidance, full BF16 weights require a **20 GB+ GPU** running with **Transformers** or **vLLM**. Additionally, `HF_TOKEN` is not configured locally.

BidRakshak AI never silently substitutes another model (such as Gemini, GPT, or Tesseract) when Patram 1.5 cannot run locally.

## 3. Supported Hosted GPU Approach (Recommended)

Run `bharatgenai/Patram1.5-7B` on a hosted GPU instance with **20 GB+ VRAM** (e.g., NVIDIA L4 24 GB, A10G 24 GB, or A100 40/80 GB) using `vLLM` or `Transformers`:

1. On the GPU host (with `HF_TOKEN` exported and model access accepted):
   ```bash
   pip install vllm
   export HF_TOKEN="hf_..."
   vllm serve "bharatgenai/Patram1.5-7B" --host 0.0.0.0 --port 8000
   ```
2. Forward port `8000` (e.g. `ssh -L 8000:localhost:8000 user@gpu-host`) or point `PATRAM_VLLM_BASE_URL` to the secured endpoint.
3. In `.env`:
   ```env
   PATRAM_BACKEND=vllm
   PATRAM_VLLM_BASE_URL=http://localhost:8000/v1
   ```
4. Run:
   ```bash
   python scripts/run_patram_test.py --backend vllm
   ```

