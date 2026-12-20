# HF Spaces test (via the HF MCP connector, using the account's ZeroGPU quota)

Prompt: "A cute ripe banana wearing tiny black sunglasses, lounging on a striped wooden beach chair at sunset, golden hour backlight, warm orange and pink sky over the ocean, playful 3D render, glossy peel texture, shallow depth of field"

| Step | Space | Result | File |
|---|---|---|---|
| Image | mcp-tools/Z-Image-Turbo (8 steps, seed 493118) | ✅ 1280x720 | banana_zimage_turbo_1280x720.png / .webp |
| Video | alexnasa/ltx-2-TURBO (Image-to-Video, Static camera, 1024x576 input) | ✅ 3.04 s, 24 fps, output 2048x1152 + AAC audio | banana_ltx2_turbo.mp4, frames: banana_ltx2_turbo_frames.jpg |
| Video (fallback) | Tamnni/Wan2.2-TI2V-5B-Demo | ⏭ not run (LTX worked; its MCP tool also has no image input, text-to-video only) | — |
| Edit | amisima1/Qwen-…-Detail-Enhancer (Qwen Edit) | ❌ `Input validation error: 32 is not of type 'string'` | — |

## Errors along the way
- LTX, empty `end_frame`: `Invalid file data format, provide a url ('http://...' or 'https://...'). Received:` (the tool requires it) → passed the same image as the last frame.
- LTX at 768x432: `ZeroGPU worker error: EinopsError` (432 isn't a multiple of 32/64) → 1024x576 worked.
- Qwen: the dedicated tool (gr12_2 …_infer) and dynamic_space both declare `resolution_multiple`, `camera_azimuth`, and `camera_elevation` as numeric enums, but the Space wants strings. A number is rejected by the Space, a string by the MCP layer. This bug belongs to the Space or its schema, and nothing on our side can work around it.
