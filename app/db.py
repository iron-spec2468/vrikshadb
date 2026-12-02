"""PostgreSQL access: one short transaction per call, switched to the role of the current user."""
from contextlib import contextmanager

import psycopg
from flask import current_app, session
from psycopg import sql
from psycopg.rows import dict_row

ROLES = ("vk_public", "vk_admin")


@contextmanager
def tx(role="vk_public"):
    """Yield a cursor running as `role` (SET LOCAL ROLE). Commits on success, rolls back on any error.
    For vk_admin the signed-in admin id is passed to the audit trigger through app.admin_id."""
    if role not in ROLES:
        raise ValueError("unknown role")
    conn = psycopg.connect(current_app.config["PG_DSN"], row_factory=dict_row)
    try:
        cur = conn.cursor()
        cur.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(role)))
        if role == "vk_admin" and session.get("admin_id") is not None:
            cur.execute("SELECT set_config('app.admin_id', %s, true)", (str(session["admin_id"]),))
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# constraint name -> message shown to the user (Table 3 of the Forms report)
MESSAGES = {
    "species_scientific_name_key": "A species with this scientific name already exists.",
    "binomial_name": "Enter the scientific name as Genus species, e.g. Tectona grandis.",
    "height_positive": "Maximum height must be between 0.1 and 120 m.",
    "species_leaf_type_check": "Choose a leaf type from the list.",
    "species_family_id_fkey": "Choose an existing plant family.",
    "species_status_id_fkey": "Choose an existing conservation status.",
    "plant_family_family_name_key": "This family is already in the database.",
    "plant_family_family_name_check": "A family name is one word ending in -aceae, e.g. Fabaceae.",
    "habitat_habitat_type_key": "This habitat is already in the database.",
    "habitat_elevation_range_check": "Elevation must look like 0-1500 m.",
    "region_state_name_key": "This state is already in the database.",
    "region_geographic_zone_check": "Choose a geographic zone from the list.",
    "species_distribution_pkey": "This species is already linked to that state.",
    "species_distribution_abundance_check": "Choose Common, Occasional or Rare.",
    "species_distribution_nativity_check": "Choose Native, Endemic or Introduced.",
    "species_distribution_region_id_fkey": "Choose an existing state.",
    "species_habitat_pkey": "This species is already linked to that habitat.",
    "species_habitat_habitat_id_fkey": "Choose an existing habitat.",
    "species_local_name_pkey": "This local name is already recorded for the species.",
    "species_local_name_language_check": "Choose a language from the list.",
    "species_local_name_local_name_check": "The local name cannot be blank.",
    "species_image_image_url_key": "An image with this file name already exists.",
    "species_image_plant_part_check": "Choose a plant part from the list.",
}


def friendly(e):
    """Turn a database error into a plain message."""
    if isinstance(e, psycopg.errors.InsufficientPrivilege):
        return "You are not allowed to do that."
    name = getattr(getattr(e, "diag", None), "constraint_name", None)
    if name in MESSAGES:
        return MESSAGES[name]
    if isinstance(e, psycopg.errors.RaiseException) or e.diag.sqlstate == "23503" and not name:
        return e.diag.message_primary
    if isinstance(e, psycopg.errors.ForeignKeyViolation):
        return "This record is still used by other records, so the change was refused."
    if isinstance(e, psycopg.errors.UniqueViolation):
        return "This record already exists."
    if isinstance(e, psycopg.errors.CheckViolation):
        return "One of the values is not allowed."
    return "The database refused the change."
