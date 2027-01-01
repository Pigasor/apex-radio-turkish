"""Export du modèle Pocket TTS français 6 couches (Kyutai, CC BY 4.0) en ONNX, pour Apex Radio.

Outil du développeur (pas dans l'appli) : il faut `pip install pocket-tts onnx` (PyTorch). Ensuite :
  python tools/pocket_export.py <dossier>          les graphes et les tables
  python tools/pocket_to_init.py <dossier>/flow_main.onnx /tmp/fm.onnx, puis quantize_dynamic (int8) : voir STATUS.md
  python -c "import pocket; pocket.voice_from_safetensors('estelle.safetensors', '<dossier>/voix/estelle.npz')"
Les fichiers obtenus sont joints à la version « voix-pocket-1 » du dépôt (voice.POCKET_URL).

Trois graphes, sans état caché (le cache K/V du transformeur est une entrée / sortie explicite, qui grandit) :
- flow_main.onnx : latents + embeddings (texte ou voix) + cache K/V de chaque couche -> sortie du transformeur
  (dernière position), logit de fin de phrase, nouveau cache ;
- flow_net.onnx : le petit réseau de flot (c, s, t, x) -> direction ;
- mimi_decoder.onnx : latents de toute la phrase -> audio 24 kHz (décodage d'un coup, état neuf).
Plus text_embed.npy (table des embeddings de texte), emb_std/emb_mean, bos.
"""

import math
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from pocket_tts import TTSModel
from pocket_tts.modules.stateful_module import init_states

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
torch.manual_seed(0)
m = TTSModel.load_model(language="french")
m.eval()
for _p in m.parameters():
    _p.requires_grad_(False)
flm = m.flow_lm
tr = flm.transformer
L = len(tr.layers)
H = tr.layers[0].self_attn.num_heads
D = tr.layers[0].self_attn.dim_per_head
print("couches", L, "têtes", H, "dim", D, "flow_type", flm.flow_type, "temp", m.temp, "eos", m.eos_threshold)


def rope(x, offset):
    B, T, Hh, Dd = x.shape
    ds = torch.arange(Dd // 2, dtype=torch.float32)
    freqs = torch.exp(ds * (-math.log(tr.max_period) * 2 / Dd))
    ts = (torch.arange(T, dtype=torch.float32) + offset).view(-1, 1, 1)
    x = x.view(B, T, Hh, Dd // 2, 2)
    xr, xi = x[..., 0], x[..., 1]
    c, s = torch.cos(freqs * ts), torch.sin(freqs * ts)
    return torch.stack([xr * c - xi * s, xr * s + xi * c], dim=-1).view(B, T, Hh, Dd)


class FlowMain(torch.nn.Module):
    def forward(self, sequence, text_embeddings, *kv):
        seq = torch.where(torch.isnan(sequence), flm.bos_emb, sequence)
        x = torch.cat([text_embeddings, flm.input_linear(seq)], dim=1)
        T = x.shape[1]
        out_kv = []
        for i, layer in enumerate(tr.layers):
            ck, cv = kv[2 * i], kv[2 * i + 1]  # [1, P, H, D]
            P = ck.shape[1]
            a = layer.self_attn
            h = layer.norm1(x)
            pr = a.in_proj(h)
            q = pr[..., : a.attn_dim].view(1, T, H, D)
            kvp = pr[..., a.attn_dim :].view(1, T, 2, H, D)
            k, v = kvp[:, :, 0], kvp[:, :, 1]
            off = ck.new_zeros(()) + P
            q, k = rope(q, off), rope(k, off)
            K = torch.cat([ck, k], dim=1)
            V = torch.cat([cv, v], dim=1)
            out_kv += [K, V]
            # masque causal : la position P+j voit les clés 0..P+j
            pq = torch.arange(T).view(-1, 1) + P
            pk = torch.arange(K.shape[1]).view(1, -1)
            mask = (pk <= pq)[None, None]
            o = F.scaled_dot_product_attention(q.transpose(1, 2), K.transpose(1, 2), V.transpose(1, 2), mask)
            o = o.transpose(1, 2).reshape(1, T, H * D)
            x = x + layer.layer_scale_1(a.out_proj(o))
            x = layer._ff_block(x)
        x = flm.out_norm(x)
        last = x[:, -1]
        if flm.z_proj is not None:
            last = flm.z_proj(last)
        return (last, flm.out_eos(last), *out_kv)


class FlowNet(torch.nn.Module):
    def forward(self, c, s, t, x):
        return flm.flow_net(c, s, t, x)


class Mimi(torch.nn.Module):
    def forward(self, latents):
        st = init_states(m.mimi, batch_size=1, sequence_length=2000)
        z = latents * flm.emb_std + flm.emb_mean
        return m.mimi.decode_from_latent(z, st)


with torch.no_grad():
    # --- flow_main
    P0, T0 = 7, 5
    kv = []
    for _ in range(L):
        kv += [torch.randn(1, P0, H, D), torch.randn(1, P0, H, D)]
    seq = torch.randn(1, 1, flm.ldim)
    te = torch.randn(1, T0, flm.dim)
    names_in = ["sequence", "text_embeddings"] + [f"{kk}{i}" for i in range(L) for kk in ("k", "v")]
    names_out = ["hidden", "eos"] + [f"new_{kk}{i}" for i in range(L) for kk in ("k", "v")]
    dyn = {"sequence": {1: "S"}, "text_embeddings": {1: "T"}}
    for i in range(L):
        dyn[f"k{i}"] = {1: "P"}
        dyn[f"v{i}"] = {1: "P"}
        dyn[f"new_k{i}"] = {1: "P2"}
        dyn[f"new_v{i}"] = {1: "P2"}
    torch.onnx.export(
        FlowMain(),
        (seq, te, *kv),
        OUT / "flow_main.onnx",
        input_names=names_in,
        output_names=names_out,
        dynamic_axes=dyn,
        opset_version=17,
        dynamo=False,
    )
    # --- flow_net
    c = torch.randn(1, flm.dim if flm.z_proj is None else flm.z_proj.out_features)
    s1, t1, x1 = torch.zeros(1, 1), torch.ones(1, 1), torch.randn(1, flm.ldim)
    torch.onnx.export(
        FlowNet(),
        (c, s1, t1, x1),
        OUT / "flow_net.onnx",
        input_names=["c", "s", "t", "x"],
        output_names=["flow"],
        opset_version=17,
        dynamo=False,
    )
    # --- mimi
    lat = torch.randn(1, 20, flm.ldim)
    torch.onnx.export(
        Mimi(),
        (lat,),
        OUT / "mimi_decoder.onnx",
        input_names=["latents"],
        output_names=["audio"],
        dynamic_axes={"latents": {1: "N"}, "audio": {2: "A"}},
        opset_version=17,
        dynamo=False,
    )
    # --- tables
    np.save(OUT / "text_embed.npy", flm.conditioner.embed.weight.numpy().astype(np.float16))
    np.save(OUT / "bos_before_voice.npy", flm.bos_before_voice.numpy())
print("export ok")
