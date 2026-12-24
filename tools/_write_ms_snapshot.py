# -*- coding: utf-8 -*-
"""把 ego 抓到的 ModelScope 页面文本写入 tools/_ms_snapshot.txt（供 ming_probe.py 读取）。

用法：ego_navigate 到 https://modelscope.cn/models?name=Ming-Image，
ego_js 取 body.innerText，把结果填进 TEXT 后运行本脚本。
"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tools', '_ms_snapshot.txt')

TEXT = """共找到 43 个结果
Ming-Image
清空
inclusionAI/Ming-Image-0.2-Design
文本生成图片
24.86B
LoRA等4个框架
inclusionAI
2026.12.01
2.7k
210
Comfy-Org/Ming-Image
212.85B
Safetensors
PyTorch
mit
comfyui
Comfy Org
2026.12.03
9.6k
33
inclusionAI/Ming-Image-0.2-Design-Layer
Safetensors等3个框架
mit
bailingmm_moe_v2_lite
inclusionAI
2026.12.02
824
14
inclusionAI/Ming-Image-0.1-Design
文本生成图片
24.86B
LoRA等4个框架
mit
inclusionAI
2026.10.14
1.0k
14
inclusionAI/Ming-Image-0.1-Design-Layer
24.86B
Safetensors等3个框架
mit
inclusionAI
2026.10.14
1.8k
8
mlx-community/Ming-Image-0.2-Design-bf16
文本生成图片
24.86B
MLX等5个框架
mit
MLX Community
2026.11.30
66
realrebelai/Ming-Image_GGUFs
文本生成图片
126.90M
LoRA等4个框架
mit
realrebelai
2026.09.25
414
Abiray/Ming-Image-0.2-Design-GGUF
文本生成图片
18.34B
LoRA等3个框架
ming-image等8个标签
Abiray
2026.11.27
251
3
mlx-community/Ming-Image-0.2-Design-Layer-8bit
图片生成图片
8.38B
MLX等4个框架
mit
MLX Community
2026.12.04
48
gguf-org/ming-image-gguf
725.55M
GGUF
PyTorch
mit
gguf-org
2026.12.04
146
mlx-community/Ming-Image-0.2-Design-Layer-4bit
图片生成图片
6.43B
MLX等5个框架
mit
MLX Community
2026.12.04
44
动画-梅凝-Ming-Image-0.2-Design-v1.0
文本生成图片
635.04M
laonansheng
2026.12.14
108
2
Xylolabs/Ming-Image-0.2-Design-GGUF
文本生成图片
6.15B
LoRA等3个框架
mit
Xylolabs
2026.12.20
139
StudioYebisu-ship-it/Ming-Image-0.2-Design-Layer-FineQuant-ComfyUI
98.17B
Safetensors
PyTorch
mit
comfyui等9个标签
StudioYebisu-ship-it
2026.12.03
238
StudioYebisu-ship-it/Ming-Image-0.2-Design-FineQuant-ComfyUI
文本生成图片
184.17B
LoRA等3个框架
mit
StudioYebisu-ship-it
2026.11.29
220
1
Ming-Image-0.2-Design · 制图大模型
126.90M
LoRA等4个框架
mit
text-to-image等7个标签
活水AI实验室
2026.12.07
54
熏儿1-动画-Ming-Image-0.2-Design-SFT-v1.0
文本生成图片
476.28M
laonansheng
2026.12.13
78
1
ddalcu/Ming-Image-0.2-Design-MLX-Serve-8bit
文本生成图片
8.38B
MLX等5个框架
mit
ddalcu
2026.11.28
85
realrebelai/Ming-Image-Design-0.2_GGUFs
文本生成图片
14.44B
LoRA等4个框架
mit
realrebelai
2026.12.01
165
mlx-community/Ming-Image-0.2-Design-4bit
文本生成图片
6.43B
MLX等5个框架
mit
MLX Community
2026.11.30
69
1
Characters of Ming Chao
793.80M
LoRA等3个框架
小鱼思思
2026.02.23
444
1
mlx-community/Ming-Image-0.2-Design-8bit
文本生成图片
8.38B
MLX等5个框架
mit
MLX Community
2026.11.30
85
依凡模特-Ming-Image-0.2-Design-v1.0
文本生成图片
635.04M
laonansheng
2026.12.10
125
Hargaret/ming_image_0.2_ling_mini_2.0_bf16_comfyui
视觉多模态理解
18.34B
Safetensors
Apache License 2.0
Hargaret
2026.11.27
5
1
convertor/ming-image-gguf
6.15B
GGUF
PyTorch
mit
gguf
convertor
2026.10.13
29
人像-夜景纱裙-Ming-Image-0.2-Design-v1.0
文本生成图片
635.04M
laonansheng
2026.12.20
97
1
Z-Image-明制汉服
文本生成图片
238.14M
xys523
2026.06.04
255
1
沛灵-动画-Ming-Image-0.2-Design-v1.0
文本生成图片
476.28M
laonansheng
2026.12.14
76
1
偶映-雪落-ming-image-0.2-design
申请制
文本生成图片
476.28M
LoRA等3个框架
偶映
2026.12.04
53
1
人像-车模1-Ming-Image-0.2-Design-v1.0
文本生成图片
476.28M
laonansheng
2026.12.09
121
1
"""


def main():
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(TEXT)
    print('WROTE', OUT, len(TEXT))


if __name__ == '__main__':
    main()
