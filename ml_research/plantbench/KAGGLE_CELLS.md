# Kaggle usage (copy-paste cells)

## 0. One-time: put `pdbench.py` on Kaggle
Upload `pdbench.py` as a private Kaggle Dataset named `pdbench-code` (New Dataset -> drag file).
Attach it to every notebook, then:

```python
!cp /kaggle/input/pdbench-code/pdbench.py /kaggle/working/pdbench.py
!pip install -q timm
import os; os.environ["PDB_WORK"] = "/kaggle/working/pdb"
```
(Internet ON for pretrained weights. For CPU-only prep notebooks pick Accelerator = None; that does NOT use GPU quota.)

## 1. Folder tree (paste output to chat for every new dataset)
```python
!python pdbench.py tree /kaggle/input --depth 4 --maxdirs 6
```

## 2. Add datasets (CPU notebook is enough)
```python
# PlantVillage full (only the 'color' folder is used)
!python pdbench.py add --name pv --kind pv --root /kaggle/input/datasets/abdallahalidev/plantvillage-dataset \
    --setting lab --background uniform --license verify

# Plant Pathology 2021 (single-label rows only)
!python pdbench.py add --name pp21 --kind pp21 --root /kaggle/input/plant-pathology-2021-fgvc8 \
    --setting field --background complex --country USA --license verify
```
Output = label table + % near-duplicate images. Paste it to the chat.
Then save `/kaggle/working/pdb/data` and `/kaggle/working/pdb/img` as a Kaggle Dataset (Save Version -> output -> New Dataset) so you never re-run prep.
In later notebooks: `!mkdir -p /kaggle/working/pdb && cp -r /kaggle/input/<your-prepped>/data /kaggle/working/pdb/ ` (and img).

## 3. First real run (apple lab -> field), 1 arch, 1 seed
```python
!python pdbench.py train --arch mobilenetv2_100 --train_sets pv --crops apple --eval_sets pp21 --seed 0
!python pdbench.py train --arch mobilenetv2_100 --train_sets pp21 --crops apple --eval_sets pv --seed 0
!python pdbench.py report
```

## 4. Sweeps (restart-safe: finished runs are skipped)
```python
import subprocess
archs = ["mobilenetv2_100","efficientnet_b0","resnet50"]
for arch in archs:
    for seed in [0,1,2]:
        for tr, ev in [("pv","pp21"),("pp21","pv")]:
            subprocess.run(f"python pdbench.py train --arch {arch} --train_sets {tr} --crops apple --eval_sets {ev} --seed {seed}", shell=True)
```
Linear probe on a foundation model (cheap, caches features):
```python
!python pdbench.py train --arch vit_small_patch14_dinov2.lvd142m --mode linear --train_sets pv --crops apple --eval_sets pp21 --seed 0
```
Binary target (when label spaces don't match, e.g. soybean vs SoyNet): add `--target binary`.
PlantVillage pretraining ablation: `--save_ckpt` on a PV run, then `--pretrain ckpt --ckpt <runs/.../model.pt>`.
