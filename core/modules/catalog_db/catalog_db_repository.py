"""Layer 2 (Repository): 6-Table SQLite WAL Catalog, 4-Zone Scan & Instant Try-On Matrix Repository (`Phase 14`)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from core.modules.catalog_db.catalog_db_model import (
    CatalogMediaZoneDto,
    CatalogSkuDto,
    CatalogSwatchVariantDto,
)
from core.modules.catalog_db.catalog_db_schema import (
    CATALOG_DB_DDL,
    DEFAULT_SWATCHES,
    seed_initial_catalog_data,
)
from core.utils.core_utils import CryptoUtils

_SKU_SELECT_SQL = (
    "SELECT sku_id, slug, title, designer, shopping_segment, studio_page, gender, "
    "garment_type, vton_category, garment_photo_type, is_unstitched_packet, "
    "buy_price_inr, stitching_price_inr, rent_3day_inr, mrp_inr, refundable_deposit_inr, "
    "recommended_model_id, primary_image_url, thumb_webp_url, reference_sheet_4zone_url, "
    "dominant_hex, weave_energy, specular_ratio, drape_physics_label, texture_lock_confidence_pct "
    "FROM catalog_skus "
    "WHERE (? = '' OR shopping_segment = ?) AND (? = '' OR gender = ?) "
    "ORDER BY sku_id ASC LIMIT ?"
)

_SKU_BY_ID_SQL = (
    "SELECT sku_id, slug, title, designer, shopping_segment, studio_page, gender, "
    "garment_type, vton_category, garment_photo_type, is_unstitched_packet, "
    "buy_price_inr, stitching_price_inr, rent_3day_inr, mrp_inr, refundable_deposit_inr, "
    "recommended_model_id, primary_image_url, thumb_webp_url, reference_sheet_4zone_url, "
    "dominant_hex, weave_energy, specular_ratio, drape_physics_label, texture_lock_confidence_pct "
    "FROM catalog_skus WHERE UPPER(sku_id) = ?"
)


class CatalogDatabaseRepository:
    """SQLite WAL repository managing the 6-table Catalog, 4-Zone Scan & Pre-Computed Try-On Matrix."""

    def __init__(self, *, db_path: str | Path | None = None) -> None:
        root = Path(__file__).resolve().parents[3]
        self._db_path = Path(db_path) if db_path is not None else (root / "outputs" / "shaadivastra_catalog.db")
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_and_seed()

    @property
    def db_path(self) -> Path:
        return self._db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA temp_store=MEMORY;")
        return conn

    def _init_and_seed(self) -> None:
        with self._connect() as conn:
            conn.executescript(CATALOG_DB_DDL)
            if int(conn.execute("SELECT COUNT(sku_id) FROM catalog_skus").fetchone()[0]) == 0:
                seed_initial_catalog_data(conn)

    def get_stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            j_mode = str(conn.execute("PRAGMA journal_mode;").fetchone()[0]).upper()
            return {
                "db_path": str(self._db_path),
                "journal_mode": j_mode,
                "skus_count": int(conn.execute("SELECT COUNT(sku_id) FROM catalog_skus").fetchone()[0]),
                "media_zones_count": int(conn.execute("SELECT COUNT(zone_id) FROM catalog_sku_media_zones").fetchone()[0]),
                "swatches_count": int(conn.execute("SELECT COUNT(swatch_id) FROM catalog_sku_swatches").fetchone()[0]),
                "inventory_sizes_count": int(conn.execute("SELECT COUNT(inv_id) FROM catalog_inventory_sizes").fetchone()[0]),
                "body_twins_count": int(conn.execute("SELECT COUNT(model_id) FROM studio_body_twins").fetchone()[0]),
                "tryon_matrix_count": int(conn.execute("SELECT COUNT(matrix_id) FROM catalog_tryon_matrix").fetchone()[0]),
            }

    @staticmethod
    def _row_to_sku_dto(row: sqlite3.Row) -> CatalogSkuDto:
        d = dict(row)
        d["is_unstitched_packet"] = bool(d.get("is_unstitched_packet", 0))
        return CatalogSkuDto(**d)

    def list_skus(
        self, *, shopping_segment: str | None = None, gender: str | None = None, limit: int = 50
    ) -> list[CatalogSkuDto]:
        seg = (shopping_segment or "").strip()
        gen = (gender or "").strip()
        lim = max(1, min(100, int(limit)))
        with self._connect() as conn:
            rows = conn.execute(_SKU_SELECT_SQL, (seg, seg, gen, gen, lim)).fetchall()
            return [self._row_to_sku_dto(r) for r in rows]

    def get_sku_detail(self, sku_id: str) -> dict[str, Any] | None:
        norm = sku_id.strip().upper()
        with self._connect() as conn:
            row = conn.execute(_SKU_BY_ID_SQL, (norm,)).fetchone()
            if row is None:
                return None
            sku = self._row_to_sku_dto(row)
            zones = [
                CatalogMediaZoneDto(**dict(z)).model_dump(mode="json")
                for z in conn.execute(
                    "SELECT angle_index, zone_role, original_image_url, zone_description FROM catalog_sku_media_zones WHERE sku_id = ? ORDER BY angle_index ASC",
                    (sku.sku_id,),
                ).fetchall()
            ]
            swatches = [
                CatalogSwatchVariantDto(
                    swatch_code=s["swatch_code"], swatch_label=s["swatch_label"],
                    hex_code=s["hex_code"], in_stock=bool(s["in_stock"]),
                ).model_dump(mode="json")
                for s in conn.execute(
                    "SELECT swatch_code, swatch_label, hex_code, in_stock FROM catalog_sku_swatches WHERE sku_id = ? ORDER BY swatch_id ASC",
                    (sku.sku_id,),
                ).fetchall()
            ]
            sizes = [
                str(r["size_label"])
                for r in conn.execute(
                    "SELECT size_label FROM catalog_inventory_sizes WHERE sku_id = ? ORDER BY inv_id ASC",
                    (sku.sku_id,),
                ).fetchall()
            ]
            return {"sku": sku.model_dump(mode="json"), "media_zones": zones, "swatches": swatches, "sizes": sizes}

    def upsert_scanned_sku(
        self, *, sku: CatalogSkuDto, zones: list[CatalogMediaZoneDto], sizes: list[str]
    ) -> tuple[int, int]:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO catalog_skus (
                    sku_id, slug, title, designer, shopping_segment, studio_page, gender,
                    garment_type, vton_category, garment_photo_type, is_unstitched_packet,
                    buy_price_inr, stitching_price_inr, rent_3day_inr, mrp_inr, refundable_deposit_inr,
                    recommended_model_id, primary_image_url, thumb_webp_url, reference_sheet_4zone_url,
                    dominant_hex, weave_energy, specular_ratio, drape_physics_label, texture_lock_confidence_pct
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(sku_id) DO UPDATE SET
                    title=excluded.title, reference_sheet_4zone_url=excluded.reference_sheet_4zone_url,
                    dominant_hex=excluded.dominant_hex, weave_energy=excluded.weave_energy,
                    specular_ratio=excluded.specular_ratio, drape_physics_label=excluded.drape_physics_label,
                    texture_lock_confidence_pct=excluded.texture_lock_confidence_pct""",
                (
                    sku.sku_id, sku.slug, sku.title, sku.designer, sku.shopping_segment, sku.studio_page,
                    sku.gender, sku.garment_type, sku.vton_category, sku.garment_photo_type,
                    1 if sku.is_unstitched_packet else 0,
                    sku.buy_price_inr, sku.stitching_price_inr, sku.rent_3day_inr, sku.mrp_inr,
                    sku.refundable_deposit_inr, sku.recommended_model_id, sku.primary_image_url,
                    sku.thumb_webp_url, sku.reference_sheet_4zone_url, sku.dominant_hex,
                    sku.weave_energy, sku.specular_ratio, sku.drape_physics_label, sku.texture_lock_confidence_pct,
                ),
            )
            for z in zones:
                conn.execute(
                    """INSERT INTO catalog_sku_media_zones (sku_id, angle_index, zone_role, original_image_url, zone_description)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(sku_id, angle_index) DO UPDATE SET
                        zone_role=excluded.zone_role, original_image_url=excluded.original_image_url,
                        zone_description=excluded.zone_description""",
                    (sku.sku_id, z.angle_index, z.zone_role, z.original_image_url, z.zone_description),
                )
            for s_code, s_label, s_hex in DEFAULT_SWATCHES:
                eff_hex = sku.dominant_hex if s_code == "original" else s_hex
                conn.execute(
                    "INSERT OR REPLACE INTO catalog_sku_swatches (sku_id, swatch_code, swatch_label, hex_code, in_stock) VALUES (?, ?, ?, ?, 1)",
                    (sku.sku_id, s_code, s_label, eff_hex),
                )
            for sz in sizes:
                conn.execute(
                    "INSERT OR IGNORE INTO catalog_inventory_sizes (sku_id, size_label, available_units) VALUES (?, ?, 5)",
                    (sku.sku_id, str(sz)),
                )
            return len(DEFAULT_SWATCHES), len(sizes)

    def lookup_tryon_matrix(
        self, *, sku_id: str, model_id: str, garment_zone: str, drape_style: str
    ) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """SELECT matrix_id, sku_id, model_id, garment_zone, drape_style, base_tryon_image_url, engine_used
                FROM catalog_tryon_matrix
                WHERE UPPER(sku_id) = ? AND LOWER(model_id) = ? AND garment_zone = ? AND drape_style = ?""",
                (sku_id.strip().upper(), model_id.strip().lower(), garment_zone.strip(), drape_style.strip()),
            ).fetchone()
            return dict(row) if row is not None else None

    def upsert_tryon_matrix(
        self, *, sku_id: str, model_id: str, garment_zone: str, drape_style: str,
        base_tryon_image_url: str, engine_used: str, render_elapsed_ms: float,
    ) -> str:
        norm_sku = sku_id.strip().upper()
        norm_mod = model_id.strip().lower()
        mat_id = CryptoUtils.cache_key("tryon_mat", "v1", f"{norm_sku}:{norm_mod}:{garment_zone}:{drape_style}")
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO catalog_tryon_matrix
                (matrix_id, sku_id, model_id, garment_zone, drape_style, base_tryon_image_url, engine_used, render_elapsed_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(sku_id, model_id, garment_zone, drape_style) DO UPDATE SET
                    base_tryon_image_url=excluded.base_tryon_image_url, engine_used=excluded.engine_used,
                    render_elapsed_ms=excluded.render_elapsed_ms""",
                (mat_id, norm_sku, norm_mod, garment_zone.strip(), drape_style.strip(), base_tryon_image_url, engine_used, render_elapsed_ms),
            )
        return mat_id
