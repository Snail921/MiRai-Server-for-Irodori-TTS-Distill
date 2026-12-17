# Adapted from the DeNA PDD model card. See LICENSE-PDD.txt.
import math
import os

import irodori_tts.inference_runtime as runtime
import torch

MODEL_4STEP = "dena-ai/Irodori-TTS-v4.1-Small-PDD-4step"
STEPS = 4 if os.getenv("MIRAI_IRODORI_HF_CHECKPOINT", "").strip() == MODEL_4STEP else 2
REVISION = (
    "9bde6eee37bb859446b5d8c6e1b1865b56b9df56" if STEPS == 4
    else "6262e32e3ac7f4218c4b95cbaa1029eaf086afa1"
)


class PDDModel(runtime.TextToLatentRFDiT):
    """出力層にステップごとの速度の head を持つ。"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        out = self.out_proj
        self.out_proj = torch.nn.Linear(out.in_features, STEPS * out.out_features)


def pdd_schedule(steps):
    """学習で使った cosine 配分の時刻列。ノイズ（t=1）から音声（t=0）へ進む。"""
    grid = torch.cos(torch.arange(129, dtype=torch.float64) * math.pi / 256)
    grid[0], grid[-1] = 1.0, 0.0
    return grid.float()[:: 128 // steps]


@torch.inference_mode()
def sample_pdd(
    model,
    text_input_ids,
    text_mask,
    ref_latent,
    ref_mask,
    sequence_length,
    *,
    caption_input_ids=None,
    caption_mask=None,
    speaker_state_override=None,
    speaker_mask_override=None,
    speaker_uncond_mode="mask",
    seed=0,
    use_context_kv_cache=True,
    **_,
):
    """誘導は重みに蒸留済みなので、各ステップは条件付きの順伝播 1 回で済む。"""
    text, text_mask, speaker, speaker_mask, caption, caption_mask = model.encode_conditions(
        text_input_ids=text_input_ids,
        text_mask=text_mask,
        ref_latent=ref_latent,
        ref_mask=ref_mask,
        caption_input_ids=caption_input_ids,
        caption_mask=caption_mask,
        speaker_state_override=speaker_state_override,
        speaker_mask_override=speaker_mask_override,
        speaker_uncond_mode=speaker_uncond_mode,
    )
    shape = (text_input_ids.shape[0], sequence_length, model.cfg.patched_latent_dim)
    x = torch.randn(shape, generator=torch.Generator().manual_seed(seed)).to(model.device)
    cache = None
    if use_context_kv_cache:
        cache = model.build_context_kv_cache(
            text_state=text, speaker_state=speaker, caption_state=caption
        )
    times = pdd_schedule(STEPS).to(model.device)
    for i in range(STEPS):
        out = model.forward_with_encoded_conditions(
            x_t=x.to(model.dtype),
            t=times[i].expand(shape[0]).to(model.dtype),
            text_state=text,
            text_mask=text_mask,
            speaker_state=speaker,
            speaker_mask=speaker_mask,
            caption_state=caption,
            caption_mask=caption_mask,
            context_kv_cache=cache,
        )
        velocity = out.reshape(*shape[:2], STEPS, shape[2])[:, :, i].float()
        x = x + (times[i + 1] - times[i]) * velocity
    return x.to(model.dtype)


# ランタイムはこの名前でモデルを作りサンプリングするので、読み込む前に差し替える
runtime.TextToLatentRFDiT = PDDModel
runtime.sample_euler_rf_cfg = sample_pdd

