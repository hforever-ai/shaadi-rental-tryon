"""SQLite WAL 6-Table DDL & Initial Catalog/Twin/Matrix Seeder (`Phase 14`)."""

from __future__ import annotations

import sqlite3

from core.catalog.body_twins_registry import ALL_STUDIO_MODELS
from core.catalog.outfits_registry import ALL_CATALOG_OUTFITS
from core.utils.core_utils import CryptoUtils, StringUtils

CATALOG_DB_DDL = """
CREATE TABLE IF NOT EXISTS catalog_skus (
    sku_id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    designer TEXT NOT NULL,
    shopping_segment TEXT NOT NULL,
    studio_page TEXT NOT NULL,
    gender TEXT NOT NULL,
    garment_type TEXT NOT NULL,
    vton_category TEXT NOT NULL,
    garment_photo_type TEXT NOT NULL,
    is_unstitched_packet INTEGER NOT NULL DEFAULT 0,
    buy_price_inr INTEGER NOT NULL,
    stitching_price_inr INTEGER NOT NULL DEFAULT 399,
    rent_3day_inr INTEGER NOT NULL,
    mrp_inr INTEGER NOT NULL,
    refundable_deposit_inr INTEGER NOT NULL DEFAULT 0,
    recommended_model_id TEXT NOT NULL,
    primary_image_url TEXT NOT NULL,
    thumb_webp_url TEXT NOT NULL,
    reference_sheet_4zone_url TEXT NOT NULL DEFAULT '',
    dominant_hex TEXT NOT NULL DEFAULT '#F0D8C7',
    weave_energy REAL NOT NULL DEFAULT 5.5,
    specular_ratio REAL NOT NULL DEFAULT 1.12,
    drape_physics_label TEXT NOT NULL DEFAULT 'Soft Breathable Matte Drape',
    texture_lock_confidence_pct REAL NOT NULL DEFAULT 88.4
);
CREATE INDEX IF NOT EXISTS idx_skus_segment_gender ON catalog_skus(shopping_segment, gender, garment_type);

CREATE TABLE IF NOT EXISTS catalog_sku_media_zones (
    zone_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku_id TEXT NOT NULL REFERENCES catalog_skus(sku_id) ON DELETE CASCADE,
    angle_index INTEGER NOT NULL CHECK(angle_index BETWEEN 1 AND 4),
    zone_role TEXT NOT NULL,
    original_image_url TEXT NOT NULL,
    zone_description TEXT NOT NULL,
    UNIQUE(sku_id, angle_index)
);

CREATE TABLE IF NOT EXISTS catalog_sku_swatches (
    swatch_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku_id TEXT NOT NULL REFERENCES catalog_skus(sku_id) ON DELETE CASCADE,
    swatch_code TEXT NOT NULL,
    swatch_label TEXT NOT NULL,
    hex_code TEXT NOT NULL,
    in_stock INTEGER NOT NULL DEFAULT 1,
    UNIQUE(sku_id, swatch_code)
);

CREATE TABLE IF NOT EXISTS catalog_inventory_sizes (
    inv_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku_id TEXT NOT NULL REFERENCES catalog_skus(sku_id) ON DELETE CASCADE,
    size_label TEXT NOT NULL,
    available_units INTEGER NOT NULL DEFAULT 5,
    UNIQUE(sku_id, size_label)
);

CREATE TABLE IF NOT EXISTS studio_body_twins (
    model_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    gender TEXT NOT NULL,
    age_group TEXT NOT NULL,
    body_shape TEXT NOT NULL,
    skin_complexion_default TEXT NOT NULL DEFAULT 'wheatish_ivory',
    image_url TEXT NOT NULL,
    thumb_webp_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS catalog_tryon_matrix (
    matrix_id TEXT PRIMARY KEY,
    sku_id TEXT NOT NULL REFERENCES catalog_skus(sku_id) ON DELETE CASCADE,
    model_id TEXT NOT NULL,
    garment_zone TEXT NOT NULL,
    drape_style TEXT NOT NULL DEFAULT 'Nivi Classic Drape',
    base_tryon_image_url TEXT NOT NULL,
    engine_used TEXT NOT NULL,
    render_elapsed_ms REAL NOT NULL DEFAULT 0.0,
    UNIQUE(sku_id, model_id, garment_zone, drape_style)
);
CREATE INDEX IF NOT EXISTS idx_tryon_lookup ON catalog_tryon_matrix(sku_id, model_id, garment_zone);
"""

DEFAULT_SWATCHES = (
    ("original", "Original Catalog Shade", "#F0D8C7"),
    ("rani_pink", "Rani Pink", "#C72C6B"),
    ("haldi_yellow", "Haldi Marigold", "#E5A918"),
    ("pista_green", "Pista Mint", "#5B9E6D"),
    ("peacock_teal", "Peacock Teal", "#1A6F82"),
    ("sindoor_red", "Sindoor Crimson", "#B22222"),
)

DEFAULT_ZONE_ROLES = (
    (1, "ZONE_1_SILHOUETTE", "Full-Length Drape & Fall Geometry"),
    (2, "ZONE_2_BODICE_NECKLINE", "Upper Neckline, Yoke & Sleeve Cut"),
    (3, "ZONE_3_WEAVE_SWATCH", "Macro Weave, Zari & Print Fidelity Lock"),
    (4, "ZONE_4_BORDER_HEM", "Lower Ghera, Hemline & Pallu Border"),
)


def seed_initial_catalog_data(conn: sqlite3.Connection) -> None:
    """Seed all 28 catalog SKUs, 112 media zones, 168 swatches, sizes, 15 body twins & initial try-on matrix."""
    for m in ALL_STUDIO_MODELS:
        m_img = str(m.get("image_url") or m.get("image") or "/static/models/model_female_1.jpg")
        conn.execute(
            """INSERT OR IGNORE INTO studio_body_twins
            (model_id, name, gender, age_group, body_shape, skin_complexion_default, image_url, thumb_webp_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                m["id"], m["name"], m["gender"], m.get("age_group", "Young Adult"),
                m.get("body_type", m.get("body_shape", "Regular")), "wheatish_ivory",
                m_img, m.get("thumb_url", m_img),
            ),
        )
    for item in ALL_CATALOG_OUTFITS:
        sku_id = str(item["id"])
        slug = f"{sku_id.lower()}-{StringUtils.to_kebab_slug(str(item['title']))}"
        img_url = str(item["image_url"])
        thumb_url = str(item.get("thumb_url", img_url))
        rec_model = str(item.get("recommended_model_id", "f1"))
        vton_cat = str(item.get("vton_category", "one-pieces"))
        conn.execute(
            """INSERT OR IGNORE INTO catalog_skus (
                sku_id, slug, title, designer, shopping_segment, studio_page, gender,
                garment_type, vton_category, garment_photo_type, is_unstitched_packet,
                buy_price_inr, stitching_price_inr, rent_3day_inr, mrp_inr, refundable_deposit_inr,
                recommended_model_id, primary_image_url, thumb_webp_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                sku_id, slug, item["title"], item.get("designer", "ShaadiVastra Studio"),
                item.get("shopping_segment", "wedding_couture"), item.get("studio_page", "/studio"),
                item.get("gender", "Bride"), item.get("garment_type", "Lehenga"),
                vton_cat, item.get("garment_photo_type", "model"),
                1 if item.get("is_unstitched_packet") else 0,
                int(item.get("buy_price", item.get("mrp", 4999))),
                int(item.get("stitching_price", 499)),
                int(item.get("rent_price", 1499)),
                int(item.get("mrp", 9999)),
                int(item.get("deposit", 1500)),
                rec_model, img_url, thumb_url,
            ),
        )
        for idx, role, desc in DEFAULT_ZONE_ROLES:
            conn.execute(
                """INSERT OR IGNORE INTO catalog_sku_media_zones
                (sku_id, angle_index, zone_role, original_image_url, zone_description)
                VALUES (?, ?, ?, ?, ?)""",
                (sku_id, idx, role, img_url, desc),
            )
        for s_code, s_label, s_hex in DEFAULT_SWATCHES:
            conn.execute(
                """INSERT OR IGNORE INTO catalog_sku_swatches
                (sku_id, swatch_code, swatch_label, hex_code, in_stock)
                VALUES (?, ?, ?, ?, 1)""",
                (sku_id, s_code, s_label, s_hex),
            )
        for sz in item.get("sizes", ["S (36)", "M (38)", "L (40)", "XL (42)"]):
            conn.execute(
                """INSERT OR IGNORE INTO catalog_inventory_sizes
                (sku_id, size_label, available_units) VALUES (?, ?, 5)""",
                (sku_id, str(sz)),
            )
        mat_id = CryptoUtils.cache_key("tryon_mat", "v1", f"{sku_id}:{rec_model}:{vton_cat}:Nivi Classic Drape")
        conn.execute(
            """INSERT OR IGNORE INTO catalog_tryon_matrix
            (matrix_id, sku_id, model_id, garment_zone, drape_style, base_tryon_image_url, engine_used, render_elapsed_ms)
            VALUES (?, ?, ?, ?, 'Nivi Classic Drape', ?, 'PreWarmed-Catalog-Twin-v1', 0.4)""",
            (mat_id, sku_id, rec_model, vton_cat, img_url),
        )
