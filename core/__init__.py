"""
ShaadiVastra Couture AI — Enterprise Modular Core Package
=========================================================
Structured into explicit, single-responsibility step folders:
  - `core.catalog`: Outfits & Body-Twin model registries
  - `core.steps.step1_guardrail`: Portrait & Garment validation + framing detection
  - `core.steps.step2_saree_reconstruction`: 3-Zone Saree Splitter + Cylindrical Nivi-Drape Warper
  - `core.steps.step3_vton_engines`: Model-wise 16-Bit Virtual Try-On engines (L4 GPU, FASHN, IDM, Leffa, Kiosk)
  - `core.steps.step4_identity_lock`: Post-VTON 100% Face, Hair & Neck Pixel-Lock Compositor
  - `core.pipeline_orchestrator`: End-to-end 4-Step Pipeline Coordinator
"""
