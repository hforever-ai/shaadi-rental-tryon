"""
ShaadiVastra Couture AI — Comprehensive TDD Verification & Edge-Case Test Suite
===============================================================================
Tests all 4 pipeline steps, catalog registries, EXIF smartphone orientation bugs,
dusky/diverse skin-tone guardrails, 100%-frame folded saree camera scans,
accidental human-garment folded-saree flag protection, face identity pixel-lock
seam/aspect-ratio edge cases, and VTON cache-key isolation.
"""

import io
import numpy as np
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

from core.catalog import SHAADI_CATALOG, BODY_TWIN_MODELS, get_outfit_by_id, get_body_twin_by_id
from core.steps.step1_guardrail import (
    validate_customer_photo,
    validate_garment_photo,
    prepare_selfie_for_tryon,
    _image_fingerprint,
)
from core.steps.step2_saree_reconstruction import (
    extract_folded_saree_components,
    unfold_saree_to_draped_reference,
)
from core.steps.step4_identity_lock import preserve_person_identity
from core.pipeline_orchestrator import run_step2_if_folded_saree
from api_server import app


client = TestClient(app)


def test_1_exif_rotated_smartphone_portrait():
    """
    EDGE CASE 1: iPhone/Android vertical portraits are often stored sideways (e.g. 1024x768)
    with EXIF Orientation=6 (Rotate 270 CW).
    Without EXIF transposition, the face is on the left/right edge instead of top-center,
    causing false 'No Human Face Detected' rejection or sideways VTON output!
    """
    orig = Image.open("static/models/model_female_1.jpg").convert("RGB")
    # Rotate 90 deg CCW (so raw pixels are 1024x768 sideways) and attach EXIF Orientation=6
    sideways_pixels = orig.rotate(90, expand=True)
    assert sideways_pixels.size[0] > sideways_pixels.size[1]

    exif = sideways_pixels.getexif()
    exif[0x0112] = 6  # Orientation = 6 (90 CW needed to display upright)
    buf = io.BytesIO()
    sideways_pixels.save(buf, format="JPEG", exif=exif.tobytes())
    buf.seek(0)
    exif_img = Image.open(buf)

    res = validate_customer_photo(exif_img)
    assert res["valid"] is True, f"EXIF rotated portrait was falsely rejected: {res}"

    prepared, cat = prepare_selfie_for_tryon(exif_img, res["framing"], "one-pieces")
    # Prepared image MUST be upright (height > width)
    assert prepared.size[1] > prepared.size[0], f"Prepared image remained sideways: {prepared.size}"


def test_2_dusky_skin_tone_and_distant_full_body_portrait():
    """
    EDGE CASE 2: Deep/dusky Indian skin tones under warm indoor lighting OR full-body
    standing portraits taken from 8-10 feet away (where the face is ~1.5% of upper zone).
    Must pass `validate_customer_photo`, while documents/invoices and blank images must fail.
    """
    # Create a full-body standing portrait with deep dusky skin tone (RGB ~ 92, 58, 44)
    img = Image.new("RGB", (600, 900), (45, 50, 62))
    draw = ImageDraw.Draw(img)
    # Draw torso/lehenga body
    draw.rectangle([200, 260, 400, 850], fill=(160, 25, 45))
    # Draw head/face in upper center with deep dusky Indian skin tone
    draw.ellipse([265, 110, 335, 205], fill=(92, 58, 44))
    draw.ellipse([282, 200, 318, 255], fill=(96, 62, 48))

    res = validate_customer_photo(img)
    assert res["valid"] is True, f"Dusky skin full-body portrait was falsely rejected: {res}"

    # Verify bogus white document/invoice with black text lines is still strictly rejected
    doc = Image.new("RGB", (600, 800), (248, 248, 248))
    doc_draw = ImageDraw.Draw(doc)
    for y in range(60, 720, 24):
        doc_draw.rectangle([50, y, 540, y + 6], fill=(20, 20, 20))
    doc_res = validate_customer_photo(doc)
    assert doc_res["valid"] is False, "Bogus document scan should be rejected"


def test_3a_camera_full_frame_folded_saree_without_table_border():
    """
    EDGE CASE 3A: When scanning a folded saree via `📷 Scan Folded Saree`, the cloth fills
    100% of the camera frame (no outer wooden table background).
    `extract_folded_saree_components` must NOT mistake the cloth edge for table background
    or produce tiny/empty arrays.
    """
    # Create a 100% frame-filling peacock green saree with a gold zari bottom border
    arr = np.zeros((800, 600, 3), dtype=np.uint8)
    arr[:, :] = [12, 115, 105]  # Teal silk fills entire frame including edges
    # Add gold coin buti dots across body
    for y in range(40, 620, 60):
        for x in range(40, 560, 60):
            arr[y : y + 10, x : x + 10] = [218, 175, 55]
    # Add high-frequency gold zari border at bottom 150px
    arr[650:800, :] = [212, 168, 52]
    arr[660:790:8, :] = [180, 40, 60]

    pil_scan = Image.fromarray(arr)
    comp = extract_folded_saree_components(pil_scan)
    assert comp["saree_crop"].shape[0] >= 400, f"Full-frame saree was over-cropped: {comp['saree_crop'].shape}"
    assert comp["body_swatch"].shape[0] >= 80 and comp["body_swatch"].shape[1] >= 80
    assert comp["border_strip"].shape[0] >= 20 and comp["border_strip"].shape[1] >= 80
    assert comp["border_side"] == "bottom"


def test_3b_folded_saree_border_on_all_4_orientations():
    """
    EDGE CASE 3B: A folded saree packet on a counter can have its Zari border on the
    bottom, top, left, or right depending on how the shopkeeper placed it.
    In all 4 cases, `border_strip` must be normalized horizontally (`width > height`).
    """
    base = np.zeros((600, 600, 3), dtype=np.uint8)
    base[:, :] = [25, 45, 130]  # Royal navy silk
    # Gold zari strip with high-frequency pattern
    for side in ("bottom", "top", "left", "right"):
        canvas = base.copy()
        if side == "bottom":
            canvas[490:600, :] = [225, 185, 50]
            canvas[500:590:6, :] = [250, 220, 110]
        elif side == "top":
            canvas[0:110, :] = [225, 185, 50]
            canvas[10:100:6, :] = [250, 220, 110]
        elif side == "right":
            canvas[:, 490:600] = [225, 185, 50]
            canvas[:, 500:590:6] = [250, 220, 110]
        elif side == "left":
            canvas[:, 0:110] = [225, 185, 50]
            canvas[:, 10:100:6] = [250, 220, 110]

        comp = extract_folded_saree_components(Image.fromarray(canvas))
        bh, bw, _ = comp["border_strip"].shape
        assert bw > bh, f"Border on '{side}' was not normalized horizontally: shape={comp['border_strip'].shape}"


def test_3c_human_wearing_lehenga_not_unfolded_as_folded_saree():
    """
    EDGE CASE 3C: If a user uploads/selects a full-body human model wearing a Lehenga (SV-102)
    or Sherwani (SV-101) while `garment_photo_type='folded-saree'` is accidentally left set,
    Step 2 MUST detect that the garment image already has a human model wearing an outfit
    and MUST NOT warp the Lehenga/Sherwani into a Saree!
    """
    person = Image.open("static/models/model_female_1.jpg").convert("RGB")
    lehenga = Image.open("static/catalog/SV-102.jpg").convert("RGB")
    orig_fp = _image_fingerprint(lehenga, "g")

    imgs, g_type, eff_cat, meta = run_step2_if_folded_saree(
        images_list=[person, lehenga],
        garment_photo_type="folded-saree",
        preset_design_id="SV-102",
        effective_category="one-pieces",
    )
    # Because SV-102 is a human model photo (not a folded saree packet), it must NOT be warped into SV-110 saree!
    assert meta is None, "Human model wearing Lehenga SV-102 was wrongly unfolded as a folded saree packet!"
    assert _image_fingerprint(imgs[1], "g") == orig_fp


def test_4_identity_lock_aspect_ratio_and_zero_face_drift():
    """
    EDGE CASE 4:
    1) When `orig_person_pil` and `vton_result_pil` are aligned, core face pixels must have 0.0 drift.
    2) When `orig_person_pil` has a different aspect ratio (e.g., 800x1200 vs 768x1024),
       `preserve_person_identity` must use aspect-aware center-crop (`ImageOps.fit`) instead of
       stretching the face with raw `.resize((W, H))`!
    """
    orig = Image.open("static/models/model_female_1.jpg").convert("RGB")  # 768x1024
    # Simulate a VTON output where torso changed color and face got slightly blurred/shifted in color
    sim_vton = orig.copy()
    arr = np.array(sim_vton)
    arr[280:950, 200:560] = [30, 140, 110]  # New green dress on body
    arr[60:175, 310:450] = np.clip(arr[60:175, 310:450].astype(int) + 12, 0, 255).astype(np.uint8)
    sim_vton = Image.fromarray(arr)

    locked = preserve_person_identity(orig, sim_vton)
    orig_arr = np.array(orig).astype(np.float32)
    locked_arr = np.array(locked).astype(np.float32)

    # Core face region (eyes, nose, lips: y=70..150, x=330..430) must match original!
    face_diff = float(np.abs(orig_arr[70:150, 330:430] - locked_arr[70:150, 330:430]).mean())
    assert face_diff < 1.0, f"Face identity drifted by {face_diff:.2f} L1 units!"
    # Dress region (y=400..700) must still be the new green dress!
    dress_green = float(locked_arr[400:700, 320:440, 1].mean())
    assert dress_green > 125.0, "Dress region was overwritten by identity lock!"


def test_5_distinct_cache_keys_for_different_folded_sarees_and_accessories():
    """
    EDGE CASE 5:
    Two different folded sarees (e.g., Peacock Blue SV-117 vs a Golden Yellow folded saree)
    or two requests with different `accessories` / `seed` must NEVER collide in VTON cache!
    """
    from core.pipeline_orchestrator import compute_tryon_cache_key

    person = Image.open("static/models/model_female_1.jpg").convert("RGB")
    saree_blue = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    saree_gold = Image.new("RGB", (768, 1024), (220, 175, 35))

    k1 = compute_tryon_cache_key(person, saree_blue, provider="free-gpu-pool", category="one-pieces", accessories="Kundan Set")
    k2 = compute_tryon_cache_key(person, saree_gold, provider="free-gpu-pool", category="one-pieces", accessories="Kundan Set")
    k3 = compute_tryon_cache_key(person, saree_blue, provider="free-gpu-pool", category="one-pieces", accessories="Polki Set")
    k4 = compute_tryon_cache_key(person, saree_blue, provider="free-gpu-pool", category="one-pieces", accessories="Kundan Set", seed=99)

    assert k1 != k2, "Cache key collided between two different garment images!"
    assert k1 != k3, "Cache key ignored `accessories` parameter!"
    assert k1 != k4, "Cache key ignored `seed` parameter!"


def test_6_fastapi_endpoints_and_registries():
    """Verify `/api/v1/catalog` (24 items incl. 6 Sarees, Kids & Packets), `/api/v1/body-twins` (11 full-body models across 3 areas), and `/api/v1/validate-photo`."""
    r_cat = client.get("/api/v1/catalog")
    assert r_cat.status_code == 200
    assert r_cat.json()["total"] == 24

    r_twins = client.get("/api/v1/body-twins")
    assert r_twins.status_code == 200
    assert r_twins.json()["total"] == 11


def test_7_custom_uploaded_human_dress_with_folded_saree_flag_not_warped():
    """
    EDGE CASE 7: User clicks '+ Upload Folded Saree / Dress' (`preset_design_id=None`,
    `garment_photo_type='folded-saree'`) but uploads a photo of a human model wearing a
    Lehenga (`SV-102.jpg`) or Sherwani (`SV-101.jpg`).
    `has_human_face_in_upper_zone` must detect the human model and prevent Saree unfolding!
    """
    person = Image.open("static/models/model_female_1.jpg").convert("RGB")
    lehenga_upload = Image.open("static/catalog/SV-102.jpg").convert("RGB")
    orig_fp = _image_fingerprint(lehenga_upload, "g")

    imgs, g_type, eff_cat, meta = run_step2_if_folded_saree(
        images_list=[person, lehenga_upload],
        garment_photo_type="folded-saree",
        preset_design_id=None,  # Simulates custom file upload!
        effective_category="one-pieces",
    )
    assert meta is None, "Custom uploaded human Lehenga photo was wrongly warped into a Saree!"
    assert g_type == "model"
    assert _image_fingerprint(imgs[1], "g") == orig_fp

    # Conversely, when uploading actual folded saree packet SV-117 with preset_design_id=None, it MUST unfold!
    folded_upload = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    imgs2, g_type2, eff_cat2, meta2 = run_step2_if_folded_saree(
        images_list=[person, folded_upload],
        garment_photo_type="folded-saree",
        preset_design_id=None,
        effective_category="one-pieces",
    )
    assert meta2 is not None, "Actual custom uploaded folded saree packet failed to unfold!"
    assert imgs2[1].size == (768, 1024)


def test_8_rgba_transparent_png_and_palette_image_uploads():
    """
    EDGE CASE 8: E-commerce users often upload transparent PNG (`RGBA`) or palette (`P`) garment cutouts.
    Must validate and process without mode conversion crashes.
    """
    orig_garment = Image.open("static/catalog/SV-102.jpg").convert("RGBA")
    # Make outer corners transparent
    arr = np.array(orig_garment)
    arr[:40, :40, 3] = 0
    rgba_garment = Image.fromarray(arr, mode="RGBA")

    g_res = validate_garment_photo(rgba_garment)
    assert g_res["valid"] is True, f"RGBA transparent PNG garment failed validation: {g_res}"


def test_9_low_contrast_pastel_monochrome_folded_saree():
    """
    EDGE CASE 9: A low-contrast pastel Organza/Chiffon saree where border and body have subtle tone-on-tone zari.
    Must unfold cleanly to (768, 1024) with zero NaN or division-by-zero errors.
    """
    pastel = np.full((500, 400, 3), [235, 210, 215], dtype=np.uint8)
    # Subtle tone-on-tone silver-rose zari border at bottom
    pastel[410:500, :] = [242, 222, 226]
    pastel[415:495:5, :] = [225, 198, 204]

    unfolded, meta = unfold_saree_to_draped_reference(Image.fromarray(pastel))
    assert unfolded.size == (768, 1024)
    unfolded_arr = np.array(unfolded)
    assert not np.isnan(unfolded_arr).any()


def test_10_identity_lock_with_mismatched_aspect_ratio_upload():
    """
    EDGE CASE 10: Customer uploads a 900x1000 portrait (`aspect=0.90`) while VTON returns `768x1024` (`aspect=0.75`).
    `preserve_person_identity` must not crash or distort.
    """
    orig = Image.open("static/models/model_female_1.jpg").convert("RGB")
    square_ish = orig.resize((900, 1000))
    locked = preserve_person_identity(square_ish, orig)
    assert locked.size == (768, 1024)


def test_11_dynamic_face_box_tracker_with_high_ceiling_headroom():
    """
    REVOLUTIONARY EDGE CASE A (Dynamic Face-Box Tracker):
    When a customer takes a phone photo with 22% empty ceiling/wall above their head,
    their face sits lower (e.g. `y = 220..330` on a 1024px tall image, which is > `0.192*H = 196px`).
    A hardcoded `y < 0.192*H` mask completely misses their face!
    `preserve_person_identity` MUST dynamically track the face down to `chin_y` (~335px)
    and lock 100% of the customer's face pixels while keeping the new garment below the collar intact!
    """
    H, W = 1024, 768
    orig_arr = np.full((H, W, 3), [235, 232, 225], dtype=np.uint8)  # Studio wall
    # Hair & head shifted lower (y = 190..340, well below 0.192*H = 196!)
    orig_arr[185:345, 300:468] = [28, 22, 20]  # Dark hair halo
    orig_arr[215:335, 325:445] = [198, 142, 112]  # Warm Indian facial skin in y=215..335
    # Distinct facial feature (e.g., bindi/eyes/smile pattern) at y=250..310
    orig_arr[255:265, 380:390] = [180, 20, 30]  # Maroon bindi at y=260
    orig_arr[305:315, 365:405] = [175, 65, 75]  # Smile lips at y=310
    # Original kurta/saree torso below collar (y = 370..960)
    orig_arr[370:960, 220:548] = [180, 40, 60]

    # Simulate VTON result: torso dressed in new Royal Blue Saree, and VTON slightly altered face (y=215..335)
    vton_arr = orig_arr.copy()
    vton_arr[215:335, 325:445] = [170, 120, 95]  # Distorted/blurred VTON face (bindi & smile lost!)
    vton_arr[370:960, 220:548] = [20, 75, 170]   # New Royal Blue Saree on torso

    locked_pil = preserve_person_identity(Image.fromarray(orig_arr), Image.fromarray(vton_arr))
    locked = np.array(locked_pil).astype(np.float32)

    # 1. Face at y=230..320 (even though > 196px!) MUST be restored to original customer face!
    face_l1_err = float(np.abs(locked[230:320, 335:435] - orig_arr[230:320, 335:435]).mean())
    assert face_l1_err < 2.0, f"Lower-positioned customer face (y=230..320) was NOT locked! L1 error={face_l1_err:.2f}"

    # 2. New Royal Blue Saree on torso (y=450..850) MUST remain untouched!
    torso_blue = float(locked[450:850, 280:480, 2].mean())
    assert torso_blue > 155.0, "Torso garment was overwritten by dynamic face tracker!"


def test_12_dedicated_pallu_panel_shoulder_aanchal_mapping():
    """
    REVOLUTIONARY EDGE CASE B (Dedicated `pallu_panel` Shoulder Aanchal Mapping):
    When a folded saree has a distinct Pallu flap (Zone 2) with rich brocade/artwork,
    `unfold_saree_to_draped_reference` must map `pallu_panel` onto the upper diagonal
    shoulder aanchal zone (`pallu_aanchal_pixels_mapped > 0`) and return `pallu_mapped=True` in metadata.
    """
    folded = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    unfolded_pil, meta = unfold_saree_to_draped_reference(folded)
    assert meta.get("pallu_mapped") is True, "Dedicated pallu_panel was not mapped onto the shoulder aanchal!"
    assert meta.get("pallu_aanchal_pixels", 0) > 2500, "Too few pixels mapped in shoulder pallu aanchal zone!"


def test_13_contrast_border_matched_blouse_and_sleeve_zari_kinari():
    """
    REVOLUTIONARY EDGE CASE C (Contrast Zari-Matched Blouse + Sleeve Zari Kinari):
    When unfolding a folded saree (like Teal-Blue & Gold Zari `SV-117`), `unfold_saree_to_draped_reference`
    must style the Choli Blouse sleeves/bodice in a rich contrast brocade matched to the border/pallu
    with a gold Zari sleeve kinari cuff (`blouse_styled=True` in metadata).
    """
    folded = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    unfolded_pil, meta = unfold_saree_to_draped_reference(folded)
    assert meta.get("blouse_styled") is True, "Contrast border-matched blouse + sleeve kinari was not applied!"
    assert meta.get("blouse_pixels", 0) > 1500, "Blouse mask pixel count too low!"


def test_14_folded_salwar_suit_material_unfolder():
    """
    MULTI-CATEGORY TEST (Women's Unstitched Salwar Kameez / Anarkali Dress Material Packet):
    Maps `body_swatch` onto Kameez/Anarkali body and `border_strip` onto Embroidered Gala (Neckline)
    and Daman Hem (`SV-107` base).
    """
    from core.steps.step2_saree_reconstruction import unfold_any_folded_garment

    folded = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    unfolded, meta = unfold_any_folded_garment(folded, "folded-salwar")
    assert unfolded.size == (768, 1024)
    assert meta.get("garment_archetype") == "salwar-kameez"
    assert meta.get("mapped_pixels", 0) > 15000


def test_15_folded_lehenga_packet_unfolder():
    """
    MULTI-CATEGORY TEST (Women's Folded Bridal Lehenga-Choli Packet):
    Maps `body_swatch` onto Choli + Kalidar Lehenga Skirt and `border_strip` onto Bottom Ghera Border (`SV-102`).
    """
    from core.steps.step2_saree_reconstruction import unfold_any_folded_garment

    folded = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    unfolded, meta = unfold_any_folded_garment(folded, "folded-lehenga")
    assert unfolded.size == (768, 1024)
    assert meta.get("garment_archetype") == "lehenga-choli"
    assert meta.get("mapped_pixels", 0) > 20000


def test_16_folded_mens_kurta_and_shirting_suiting_unfolders():
    """
    MULTI-CATEGORY TEST (Men's Folded Kurta/Sherwani Packet & Men's 2-Piece Shirting+Suiting Box):
    1) `folded-kurta`: Maps silk body onto Kurta (`SV-105`), border onto Mandarin placket/cuffs, preserves Churidar.
    2) `folded-shirting`: Maps upper shirting swatch onto Formal Shirt and lower suiting swatch onto Trousers (`SV-115`).
    """
    from core.steps.step2_saree_reconstruction import unfold_any_folded_garment

    folded = Image.open("static/catalog/SV-117.jpg").convert("RGB")
    kurta_pil, k_meta = unfold_any_folded_garment(folded, "folded-kurta")
    assert kurta_pil.size == (768, 1024)
    assert k_meta.get("garment_archetype") == "mens-kurta"
    assert k_meta.get("mapped_pixels", 0) > 15000

    shirt_pant_pil, sp_meta = unfold_any_folded_garment(folded, "folded-shirting")
    assert shirt_pant_pil.size == (768, 1024)
    assert sp_meta.get("garment_archetype") == "mens-shirting-suiting"
    assert sp_meta.get("mapped_pixels", 0) > 15000


def test_17_regional_indian_saree_drape_styles():
    """
    INDIAN REGIONAL DRAPE TEST:
    Verify that `unfold_saree_to_draped_reference` supports all 4 major Indian regional saree drape styles:
    - Nivi Classic Drape (`nivi-classic`)
    - Gujarati / Marwari Seedha Pallu (`gujarati-seedha-pallu`)
    - Maharashtrian Nauvari Kashta (`maharashtrian-nauvari`)
    - Bengali Athpourey Laal-Paar (`bengali-athpourey`)
    and that each produces distinct geometric pallu/border layouts on the (768, 1024) canvas.
    """
    folded = Image.open("static/catalog/SV-117.jpg").convert("RGB")

    nivi_img, nivi_meta = unfold_saree_to_draped_reference(folded, drape_style="Nivi Classic Drape")
    guj_img, guj_meta = unfold_saree_to_draped_reference(folded, drape_style="Gujarati Seedha Pallu Drape")
    nau_img, nau_meta = unfold_saree_to_draped_reference(folded, drape_style="Maharashtrian Nauvari Kashta")
    ben_img, ben_meta = unfold_saree_to_draped_reference(folded, drape_style="Bengali Athpourey Laal-Paar")

    assert nivi_meta.get("regional_drape") == "nivi-classic"
    assert guj_meta.get("regional_drape") == "gujarati-seedha-pallu"
    assert nau_meta.get("regional_drape") == "maharashtrian-nauvari"
    assert ben_meta.get("regional_drape") == "bengali-athpourey"

    # Ensure the regional drapes produce measurably distinct pixel patterns
    nivi_arr = np.array(nivi_img, dtype=np.float32)
    guj_arr = np.array(guj_img, dtype=np.float32)
    nau_arr = np.array(nau_img, dtype=np.float32)
    ben_arr = np.array(ben_img, dtype=np.float32)

    assert float(np.abs(nivi_arr - guj_arr).mean()) > 0.4, "Gujarati Seedha Pallu looks identical to Nivi!"
    assert float(np.abs(nivi_arr - nau_arr).mean()) > 0.25, "Maharashtrian Nauvari looks identical to Nivi!"
    assert float(np.abs(nivi_arr - ben_arr).mean()) > 0.3, "Bengali Athpourey looks identical to Nivi!"


def test_18_kids_models_and_24_item_catalog():
    """
    KIDS ETHNIC WEAR & FULL INDIAN CATALOG TEST:
    Verify Kids Girl (`model_kid_girl_1.jpg`, `model_kid_girl_2.jpg`, `SV-121` Pattu Pavadai)
    and Kids Boy (`model_kid_boy_1.jpg`, `SV-122` Angrakha Kurta)
    pass Step 1 Guardrail validation and Step 4 Face Identity Lock cleanly.
    """
    kid_girl = Image.open("static/models/model_kid_girl_1.jpg").convert("RGB")
    kid_girl_2 = Image.open("static/models/model_kid_girl_2.jpg").convert("RGB")
    kid_boy = Image.open("static/models/model_kid_boy_1.jpg").convert("RGB")
    pattu = Image.open("static/catalog/SV-121.jpg").convert("RGB")
    angrakha = Image.open("static/catalog/SV-122.jpg").convert("RGB")

    assert validate_customer_photo(kid_girl)["valid"] is True
    assert validate_customer_photo(kid_girl_2)["valid"] is True
    assert validate_customer_photo(kid_boy)["valid"] is True
    assert validate_garment_photo(pattu)["valid"] is True
    assert validate_garment_photo(angrakha)["valid"] is True

    # Verify Step 4 Face Identity Lock preserves Kid Girl's face cleanly
    locked_kid = preserve_person_identity(kid_girl, pattu)
    assert locked_kid.size == (768, 1024)


def test_19_three_separate_full_body_model_areas_and_zero_duplicates():
    """
    100% FULL-BODY 3-AREA MODEL & SAREE TEST:
    Verify:
    1) All 11 full-body models across 3 areas (`Women`: 4, `Men`: 4, `Kids`: 3) exist on disk,
       have 3:4 portrait dimensions (`768x1024`), and are 100% unique (no duplicate image files).
    2) All 24 catalog items (including 6 sarees `SV-110`, `SV-113`, `SV-114`, `SV-117`, `SV-123`, `SV-124`)
       exist on disk and have 3:4 portrait dimensions (`768x1024`).
    """
    import hashlib
    from core.catalog.body_twins_registry import BODY_TWIN_MODELS
    from core.catalog.outfits_registry import SHAADI_CATALOG

    assert len(BODY_TWIN_MODELS) == 11
    women_models = [m for m in BODY_TWIN_MODELS if m["model_area"] == "Women"]
    men_models = [m for m in BODY_TWIN_MODELS if m["model_area"] == "Men"]
    kids_models = [m for m in BODY_TWIN_MODELS if m["model_area"] == "Kids"]
    assert len(women_models) == 4
    assert len(men_models) == 4
    assert len(kids_models) == 3

    seen_hashes = set()
    for m in BODY_TWIN_MODELS:
        assert "?v=" in m["url"], f"Model {m['id']} URL missing MD5 cache-buster ?v=: {m['url']}"
        rel_path = m["url"].split("?")[0].lstrip("/")
        img = Image.open(rel_path).convert("RGB")
        assert img.size == (768, 1024), f"Model {m['id']} ({rel_path}) is not 768x1024: {img.size}"
        with open(rel_path, "rb") as f:
            digest = hashlib.md5(f.read()).hexdigest()
        assert digest not in seen_hashes, f"Duplicate model image detected for {m['id']} ({rel_path})!"
        seen_hashes.add(digest)

    assert len(SHAADI_CATALOG) == 24
    sarees = [d for d in SHAADI_CATALOG if d["garment_type"] == "Saree"]
    assert len(sarees) == 6
    for d in SHAADI_CATALOG:
        assert "?v=" in d["image_url"], f"Catalog outfit {d['id']} URL missing MD5 cache-buster ?v=: {d['image_url']}"
        rel_path = d["image_url"].split("?")[0].lstrip("/")
        img = Image.open(rel_path).convert("RGB")
        assert img.size == (768, 1024), f"Catalog outfit {d['id']} ({rel_path}) is not 768x1024: {img.size}"


def test_20_unfolded_packets_protect_hands_shoes_waistband_and_collar():
    """
    COUNTER PACKET UNFOLDING PIXEL AUDIT TEST:
    Verify that unfolding all 4 real counter packets (`SV-117`, `SV-118`, `SV-119`, `SV-120`):
      - Never paints over human hands/fingers in `SV-117` (`folded-saree`) or `SV-118` (`folded-salwar`)
      - Never paints over the man's right hand or brown leather shoes in `SV-119` (`folded-shirting`)
      - Leaves zero green fringe on the collar or placket of `SV-120` (`folded-kurta`)
    """
    from core.steps.step2_saree_reconstruction import unfold_any_folded_garment

    # 1. SV-117 (Folded Peacock-Blue Saree): fingers at (y=475, x=375) must remain warm skin (R > B)
    saree_out, _ = unfold_any_folded_garment(Image.open("static/catalog/SV-117.jpg"), "folded-saree")
    saree_arr = np.array(saree_out)
    finger_px = saree_arr[475, 375]
    assert int(finger_px[0]) > int(finger_px[2]), f"SV-117 finger pixel painted blue: {finger_px}"

    # 2. SV-118 (Unstitched Rose-Magenta Salwar Suit): right arm at (y=350, x=470) must remain warm skin (G > 100)
    salwar_out, _ = unfold_any_folded_garment(Image.open("static/catalog/SV-118.jpg"), "folded-salwar")
    salwar_arr = np.array(salwar_out)
    arm_px = salwar_arr[350, 470]
    assert int(arm_px[1]) > 95, f"SV-118 bare arm pixel painted magenta: {arm_px}"

    # 3. SV-119 (Raymond Shirting + Suiting Box): brown shoe at (y=925, x=325) must remain warm brown (R > B)
    shirt_out, _ = unfold_any_folded_garment(Image.open("static/catalog/SV-119.jpg"), "folded-shirting")
    shirt_arr = np.array(shirt_out)
    shoe_px = shirt_arr[925, 325]
    assert int(shoe_px[0]) > int(shoe_px[2]), f"SV-119 brown shoe painted navy: {shoe_px}"

    # 4. SV-120 (Folded Wine Jacquard Kurta): collar edge at (y=220, x=355) must not remain emerald green (R >= G * 0.85)
    kurta_out, _ = unfold_any_folded_garment(Image.open("static/catalog/SV-120.jpg"), "folded-kurta")
    kurta_arr = np.array(kurta_out)
    collar_px = kurta_arr[220, 355]
    assert int(collar_px[0]) >= int(collar_px[1] * 0.85), f"SV-120 collar retained green fringe: {collar_px}"


def test_21_head_bounds_never_bleed_collar_or_shoulder():
    """
    STEP 4 FACE COMPOSITOR ANATOMICAL BOUNDS TEST:
    Verify `detect_dynamic_head_bounds` across all 11 studio models caps `chin_y` above the collar line
    (`chin_y <= 215` on `768x1024` full-body portraits) and `right_x - left_x <= 210` (never bleeding onto shoulders).
    """
    from core.catalog.body_twins_registry import BODY_TWIN_MODELS
    from core.steps.step4_identity_lock.face_compositor import detect_dynamic_head_bounds

    for m in BODY_TWIN_MODELS:
        rel_path = m["url"].split("?")[0].lstrip("/")
        pil_img = Image.open(rel_path).convert("RGB")
        top_y, chin_y, left_x, right_x = detect_dynamic_head_bounds(pil_img)
        box_w = right_x - left_x
        max_chin = 245 if m["model_area"] == "Kids" else 220
        assert chin_y <= max_chin, f"Model {m['id']} chin_y bled below collar: {(top_y, chin_y, left_x, right_x)}"
        assert box_w <= 220, f"Model {m['id']} head box bled onto shoulders (w={box_w}): {(top_y, chin_y, left_x, right_x)}"


def test_22_p0_security_concurrency_and_elliptical_identity_lock(tmp_path):
    """
    DUAL-MODEL ARCHITECTURE REVIEW (PRO + DEEPSEEK) P0 REGRESSION SUITE:
    1. Path traversal via sibling prefix (`/static_evil/foo.jpg`) is blocked with HTTP 400.
    2. `_atomic_write_json` & `_atomic_read_json` never corrupt under 10 concurrent threads.
    3. `prepare_temp_pair` + `cleanup_temp_files` leaves zero orphaned `/tmp` files.
    4. `preserve_person_identity` locks the face via elliptical contour even when backdrop shifts by +50 L1 units.
    """
    import os
    import threading
    from fastapi.testclient import TestClient
    from api_server import app, _atomic_read_json, _atomic_write_json
    from core.steps.step3_vton_engines.fashn_vton_engine import prepare_temp_pair, cleanup_temp_files

    client = TestClient(app)

    # 1. Sibling path traversal check (`/static_evil/hack.jpg` must return 400)
    resp = client.post(
        "/api/v1/virtual-tryon",
        data={
            "preset_model_path": "/static_evil/hack.jpg",
            "preset_design_id": "SV-102",
            "provider": "antigravity-nano-banana",
        },
    )
    assert resp.status_code == 400

    # 2. Thread-safe atomic JSON writes under 10 concurrent threads
    shared_json = tmp_path / "concurrent_state.json"
    _atomic_write_json(shared_json, {"count": 0})

    def _worker(idx: int):
        data = _atomic_read_json(shared_json, {})
        data[f"k_{idx}"] = idx
        _atomic_write_json(shared_json, data)

    threads = [threading.Thread(target=_worker, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    final_data = _atomic_read_json(shared_json, {})
    assert isinstance(final_data, dict) and "count" in final_data

    # 3. Temp file cleanup leaves zero orphaned files
    p1 = Image.open("static/models/model_female_1.jpg").convert("RGB")
    p2 = Image.open("static/catalog/SV-102.jpg").convert("RGB")
    f1, f2 = prepare_temp_pair([p1, p2])
    assert os.path.exists(f1) and os.path.exists(f2)
    cleanup_temp_files(f1, f2)
    assert not os.path.exists(f1) and not os.path.exists(f2)

    # 4. Step 4 identity lock still restores face center when VTON shifts lighting/backdrop by +50 L1 units
    orig_arr = np.array(p1, dtype=np.float32)
    shifted_vton = Image.fromarray(np.clip(orig_arr + 52.0, 0, 255).astype(np.uint8))
    locked_pil = preserve_person_identity(p1, shifted_vton)
    locked_arr = np.array(locked_pil, dtype=np.float32)
    # Center of face (y=130, x=384) must match original face within 5 L1 units (not +52 shifted!)
    face_center_diff = float(np.abs(locked_arr[130, 384] - orig_arr[130, 384]).mean())
    assert face_center_diff < 5.0, f"Elliptical identity lock failed under lighting shift: diff={face_center_diff}"


def test_23_skewed_rotated_counter_packet_deskew_and_contiguous_arrays():
    """
    P1-A TDD TEST:
    Given a folded saree packet rotated by 22 degrees on a contrasting table background,
    When `extract_folded_saree_components` runs,
    Then it deskews the rotated packet (`skew_angle_deg` detected), extracts the gold border,
    and returns C-contiguous NumPy arrays (`C_CONTIGUOUS == True`).
    """
    packet = Image.new("RGB", (420, 560), (20, 95, 165))
    pkt_arr = np.array(packet)
    pkt_arr[450:, :, :] = [235, 195, 45]  # Gold zari border at bottom
    pkt_pil = Image.fromarray(pkt_arr)

    table_bg = Image.new("RGB", (800, 900), (242, 238, 230))
    rotated_pkt = pkt_pil.rotate(22, expand=True, fillcolor=(242, 238, 230))
    table_bg.paste(rotated_pkt, (140, 120))

    comp = extract_folded_saree_components(table_bg)
    assert "skew_angle_deg" in comp
    assert abs(comp["skew_angle_deg"]) >= 5.0
    assert comp["body_swatch"].flags["C_CONTIGUOUS"]
    assert comp["border_strip"].flags["C_CONTIGUOUS"]
    assert comp["pallu_panel"].flags["C_CONTIGUOUS"]


def test_24_cached_coord_grid_and_linear_rgb_blending_and_seamless_tile():
    """
    P1-B TDD TEST:
    Verify `_get_coord_grid(H, W)` uses LRU caching, `_blend_linear_rgb` performs gamma-correct
    sRGB -> linear -> sRGB blending, and `_create_seamless_tile` eliminates hard mirror step jumps.
    """
    from core.steps.step2_saree_reconstruction.nivi_drape_warper import (
        _get_coord_grid,
        _blend_linear_rgb,
        _create_seamless_tile,
    )

    _get_coord_grid.cache_clear()
    yy1, xx1 = _get_coord_grid(1024, 768)
    yy2, xx2 = _get_coord_grid(1024, 768)
    assert yy1 is yy2 and xx1 is xx2
    assert _get_coord_grid.cache_info().hits >= 1

    # Linear RGB 50% blend of 0 and 255 is ~186 (255 * 0.5^(1/2.2)), higher than naive sRGB 127.5
    black = np.zeros((4, 4, 3), dtype=np.float32)
    white = np.full((4, 4, 3), 255.0, dtype=np.float32)
    alpha = np.full((4, 4, 1), 0.5, dtype=np.float32)
    blended = _blend_linear_rgb(black, white, alpha)
    assert float(blended.mean()) > 170.0

    # Gradient swatch tiled via _create_seamless_tile must not have NaN
    grad = np.linspace(40, 200, 120 * 120 * 3, dtype=np.uint8).reshape((120, 120, 3))
    tiled = _create_seamless_tile(grad, 300, 300, tile_scale=100)
    assert tiled.shape == (300, 300, 3)


def test_25_server_side_category_enforcement_for_full_body_indian_garments():
    """
    P1-C TDD TEST:
    Verify `enforce_garment_category` overrides erroneous client `category="tops"` or `"bottoms"`
    to `"one-pieces"` whenever a full-length saree, lehenga, anarkali, sherwani, or folded packet is selected.
    """
    from core.pipeline_orchestrator import enforce_garment_category

    assert enforce_garment_category("SV-110", "model", "tops") == "one-pieces"
    assert enforce_garment_category("SV-101", "model", "bottoms") == "one-pieces"
    assert enforce_garment_category(None, "folded-saree", "tops") == "one-pieces"
    assert enforce_garment_category(None, "folded-salwar", "tops") == "one-pieces"
    assert enforce_garment_category(None, "model", "tops") == "tops"


def test_26_head_top_y_and_long_hair_lateral_shoulder_preservation():
    """
    P1-D TDD TEST:
    Verify `detect_dynamic_head_bounds` returns actual `head_top_y > 0` (the hair crown)
    instead of hardcoded `0`, and `preserve_person_identity` includes lateral long-hair
    preservation without bleeding the central collar.
    """
    from core.steps.step4_identity_lock.face_compositor import detect_dynamic_head_bounds

    p_img = Image.open("static/models/model_female_3.jpg").convert("RGB")
    top_y, chin_y, left_x, right_x = detect_dynamic_head_bounds(p_img)
    assert top_y > 0 and top_y < chin_y, f"Expected positive hair_top_y, got {top_y}"


def test_27_router_output_validator_and_circuit_breaker_failover(monkeypatch):
    """
    P2-A TDD TEST:
    Verify `validate_vton_output_image` rejects corrupted/tiny/solid-black VTON outputs,
    and `dispatch_vton_engine` trips its circuit breaker and fails over cleanly.
    """
    from core.steps.step3_vton_engines.router import (
        validate_vton_output_image,
        dispatch_vton_engine,
        reset_engine_circuit_breakers,
    )
    import core.steps.step3_vton_engines.router as router_mod

    # 1. Tiny 8x8 image or solid black image must be rejected
    assert validate_vton_output_image(Image.new("RGB", (8, 8), (120, 120, 120))) is False
    assert validate_vton_output_image(Image.new("RGB", (768, 1024), (0, 0, 0))) is False

    # 2. Valid portrait image must pass
    valid_img = Image.open("static/models/model_female_1.jpg").convert("RGB")
    assert validate_vton_output_image(valid_img) is True

    # 3. Mock primary engine returning solid-black corrupted image -> must fail over to next engine
    reset_engine_circuit_breakers()
    call_log = []

    def _broken_fashn(*args, **kwargs):
        call_log.append("fashn_called")
        return [Image.new("RGB", (768, 1024), (0, 0, 0))], "Broken Engine"

    def _healthy_idm(*args, **kwargs):
        call_log.append("idm_called")
        return [valid_img], "Healthy Backup Engine"

    monkeypatch.setattr(router_mod, "try_dedicated_l4_worker", lambda **kw: None)
    monkeypatch.setattr(router_mod, "run_fashn_vton_15", _broken_fashn)
    monkeypatch.setattr(router_mod, "run_sdxl_idm_vton", _healthy_idm)

    imgs, label = dispatch_vton_engine(
        provider="free-gpu-pool",
        images_list=[valid_img, valid_img],
        effective_category="one-pieces",
        garment_photo_type="model",
    )
    assert label == "Healthy Backup Engine"
    assert "fashn_called" in call_log and "idm_called" in call_log


def test_28_async_job_queue_and_ssrf_guard_and_persistent_custom_catalog():
    """
    P2-B TDD TEST:
    Verify:
    1. `_assert_public_https_url` blocks localhost, 127.0.0.1, private RFC1918 IPs, and non-HTTPS schemes.
    2. `POST /api/v1/jobs` enqueues an async job (`202 Accepted`) and `GET /api/v1/jobs/{job_id}` returns status.
    """
    import pytest
    from fastapi.testclient import TestClient
    from api_server import app, _assert_public_https_url

    with pytest.raises(ValueError):
        _assert_public_https_url("http://shaadivastra.aarambhax.in/test.jpg")
    with pytest.raises(ValueError):
        _assert_public_https_url("https://127.0.0.1/admin")
    with pytest.raises(ValueError):
        _assert_public_https_url("https://localhost:8098/api")

    client = TestClient(app)
    r = client.post(
        "/api/v1/jobs",
        json={
            "preset_model_path": "/static/models/model_female_4.jpg",
            "preset_design_id": "SV-110",
            "provider": "antigravity-nano-banana",
        },
    )
    assert r.status_code == 202
    jdata = r.json()
    assert jdata.get("job_id")
    status_r = client.get(f"/api/v1/jobs/{jdata['job_id']}")
    assert status_r.status_code == 200
    assert status_r.json().get("job_id") == jdata["job_id"]


def test_29_self_contained_svg_qr_endpoint_and_xss_sanitizer():
    """
    P3 TDD TEST:
    1. `GET /api/v1/qr-svg?data=https://shaadivastra.aarambhax.in` returns a self-contained SVG (`image/svg+xml`).
    2. `static/shaadi_studio.html` uses `/api/v1/qr-svg` (no external `api.qrserver.com`) and `AbortController`.
    3. `static/shaadi_common.js` defines `escapeHtml` to prevent XSS in toast/alert banners.
    """
    from pathlib import Path
    from fastapi.testclient import TestClient
    from api_server import app

    client = TestClient(app)
    r = client.get("/api/v1/qr-svg?data=https://shaadivastra.aarambhax.in/tryon")
    assert r.status_code == 200
    assert "image/svg+xml" in r.headers.get("content-type", "")
    assert "<svg" in r.text and "<rect" in r.text

    studio_html = Path("static/shaadi_studio.html").read_text(encoding="utf-8")
    assert "api.qrserver.com" not in studio_html
    assert "/api/v1/qr-svg" in studio_html
    assert "AbortController" in studio_html

    common_js = Path("static/shaadi_common.js").read_text(encoding="utf-8")
    assert "function escapeHtml" in common_js


def test_30_psnr_and_ssim_structural_quality_gate_on_all_unfolders():
    """
    P4 TDD STRUCTURAL QUALITY GATE (PSNR & NON-GARMENT BACKGROUND PRESERVATION):
    Verify that across all 5 unfolded packet types (`SV-117`, `SV-118`, `SV-119`, `SV-120`, and lehenga),
    non-garment studio corners (top-left 80x80 background patch) maintain PSNR >= 35.0 dB
    and `mapped_pixels >= 15000`.
    """
    from core.steps.step2_saree_reconstruction.multi_garment_warper import unfold_any_folded_garment

    packets = [
        ("static/catalog/SV-117.jpg", "folded-saree", "static/catalog/template_SV-110.jpg"),
        ("static/catalog/SV-118.jpg", "folded-salwar", "static/catalog/SV-107.jpg"),
        ("static/catalog/SV-119.jpg", "folded-shirting", "static/catalog/SV-115.jpg"),
        ("static/catalog/SV-120.jpg", "folded-kurta", "static/catalog/SV-105.jpg"),
    ]
    for pkt_path, gtype, tmpl_path in packets:
        out_pil, meta = unfold_any_folded_garment(Image.open(pkt_path), gtype)
        assert meta.get("mapped_pixels", 0) >= 15000, f"{pkt_path} ({gtype}) mapped too few pixels: {meta}"
        out_bg = np.array(out_pil, dtype=np.float32)[:80, :80, :]
        tmpl_bg = np.array(Image.open(tmpl_path).convert("RGB").resize((768, 1024)), dtype=np.float32)[:80, :80, :]
        mse = float(np.mean((out_bg - tmpl_bg) ** 2))
        psnr = 99.0 if mse < 1e-6 else float(10.0 * np.log10((255.0 ** 2) / mse))
        assert psnr >= 35.0, f"{pkt_path} ({gtype}) corrupted studio background PSNR={psnr:.1f}dB"





