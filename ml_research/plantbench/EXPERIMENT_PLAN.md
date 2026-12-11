# Experiment order + GPU-hour budget

All throughput numbers are **estimates for a Kaggle T4, AMP, images pre-resized to 256 short side, 4 CPU workers**. The harness logs real `train_imgs_per_s` and wall time per run (`runs/ledger.csv`). After the first 3 runs, replace these numbers with measured ones.

Rough fine-tune speed (img/s): MobileNetV2 ~600 (CPU-bound), EffNet-B0 ~400, ViT-S ~380, ResNet50 ~280, Swin-T ~190, ConvNeXt-T ~180, ViT-B/DINOv2-B ~110.
Typical run = 5k train imgs x 15 epochs = 75k img-passes, about 4-6 min = ~0.1 GPU-h (PP2021, ~11k train imgs, ~0.2 h).

| Phase | What | Runs | GPU-h |
|---|---|---|---|
| P0 | `add` all datasets (resize, hash, dedup, split). CPU notebook, **no GPU quota** | - | 0 |
| P1 | Smoke test + throughput check on GPU (1 arch, apple) | 3 | 0.5 |
| P2 | **Linear probes**, 8 frozen backbones (DINOv2 S/B, CLIP B, SigLIP, BioCLIP via later patch, ViT-S/ResNet50/ConvNeXt-T IN) on all datasets, all protocols. Features cached once per arch x dataset | ~300 heads, 8 extractions | 1.5 |
| P3 | **Core fine-tune grid**: 6 archs x ~9 train configs x 3 seeds, each evaluated on all same-crop sets + PlantDoc | ~160 | 16 |
| P4 | Pretraining ablation scratch / ImageNet / PlantVillage: 2 archs, 5 train configs, 3 seeds (ImageNet reused from P3) + 2 PV pretrains | ~60 | 7.5 |
| P5 | Loss/aug ablation (wce, focal, RandAug, MixUp, CutMix): 1 cheap arch, 4 hard sets, 3 seeds | ~60 | 4 |
| P6 | **Shortcut audit**: background-only / masked-input models per dataset (needs new code), 2 archs, 3 seeds | ~90 | 4 |
| P7 | Few-shot (5/10/20/50): linear on cached feats + fine-tune for 2 archs | ~150 | 3.5 |
| P8 | Robustness (blur/JPEG/lighting/bg swap): eval-only on saved ckpts (`--save_ckpt`) | eval | 3 |
| P9 | Foundation-model fine-tune (DINOv2-B, CLIP-B) on 5 train configs x 3 seeds | ~30 | 7.5 |
| | **Total** | | **~47** |
| | +25% for reruns/bugs | | **~60 = about 2 weeks of quota** |

## Order
1. **Week 1, step 1:** P0 apple (PV + PP2021) -> P1 -> apple lab->field with MobileNetV2, 1 seed. This is the end-to-end proof. Fix pipeline problems here, not after 100 runs.
2. P2 on apple, then maize. Linear probes give the whole protocol grid cheaply and early.
3. P3 on apple + maize (3 archs first, then the rest). Add chilli/groundnut/soybean as their second sources arrive.
4. P6 shortcut audit as soon as 5+ datasets are indexed. This is the headline claim, so it must not be left to the end.
5. P4, P5, P7, P8, P9 in that order. Cut P9 first if quota runs out.

## Honest weaknesses (read these)
- **Maize pair is weaker than it looks.** PlantVillage corn = {gray_leaf_spot, common_rust, northern_leaf_blight, healthy}. Tanzania = {MLN, MSV, healthy}. They share only `healthy`, so PV<->Tanzania is not a disease-level cross-dataset test. Use `--target binary` for that pair, and use PlantDoc corn / TOM2024 / NLB for disease-level maize transfer. Check TOM2024's 10 maize classes first.
- **PlantDoc corn names** (corn_leaf_blight, corn_rust) are mapped to NLB and common_rust in `DISEASE_ALIAS`. That is a guess. Verify with the class list before trusting it.
- **Apple PV vs PP2021 shares only scab, rust, healthy.** PV has black_rot, PP2021 has frog_eye/powdery/complex. I did not merge black_rot with frog_eye_leaf_spot. PP2021 multi-label rows are dropped (logged %).
- **Dedup is a lower bound.** 64-bit dhash with Hamming <= 3 catches re-saves/rescales only, not rotated copies or different shots of the same leaf. PlantVillage has many of those. Later add embedding-cluster grouping (DINOv2 cosine) before claiming leak-free splits.
- **Hyperparameters are untuned** (AdamW, 15 epochs, lr by family). Fine for a benchmark if the same recipe is used everywhere and stated; tune on val for 1-2 sets only if reviewers push.
- **Tested on CPU with synthetic images only.** AMP/GPU path, pretrained-weight downloads for ViT/DINOv2/Swin, and the real PV/PP2021 folder layouts are not yet verified. The first Kaggle run is the real test; paste me any error.
- **Not built yet:** few-shot sampler, corruption eval, background-only/mask input for the shortcut audit, BioCLIP/open_clip, ONNX latency, novelty check. These come after the first results.
