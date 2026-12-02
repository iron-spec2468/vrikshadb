"""Administrator pages: sign-in, species and reference-data management, linked records, audit log."""
import secrets
import time
from functools import wraps
from pathlib import Path

import psycopg
from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for)
from PIL import Image, UnidentifiedImageError

from . import validators as v
from .db import friendly, tx
from .public import lookups

bp = Blueprint("admin", __name__)


def admin_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("admin_id"):
            return redirect(url_for("admin.login", next=request.path))
        return fn(*a, **kw)
    return wrapper


def safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") and "\\" not in target else None


# ------------------------------------------------------------------ sign-in with throttling
def _fails():
    store = current_app.extensions.setdefault("login_fails", {})
    return store


@bp.route("/login", methods=["GET", "POST"])
def login():
    errors = {}
    if request.method == "POST":
        vals, errors = v.admin_login(request.form)
        key = (vals["email"], request.remote_addr)
        now = time.time()
        window = current_app.config["LOGIN_WINDOW_SEC"]
        recent = [t for t in _fails().get(key, []) if now - t < window]
        _fails()[key] = recent
        if len(recent) >= current_app.config["LOGIN_MAX_FAILS"]:
            abort(429)
        if not errors:
            with tx("vk_public") as cur:
                cur.execute("SELECT vk_admin_login(%s, %s) AS id", (vals["email"], vals["password"]))
                admin_id = cur.fetchone()["id"]
            if admin_id:
                _fails().pop(key, None)
                nxt = safe_next(request.args.get("next"))
                session.clear()                                   # new session after sign-in
                session["admin_id"] = admin_id
                session.permanent = True
                with tx("vk_admin") as cur:
                    cur.execute("SELECT name FROM admin WHERE admin_id = %s", (admin_id,))
                    session["admin_name"] = cur.fetchone()["name"]
                flash("Signed in.", "ok")
                return redirect(nxt or url_for("admin.dashboard"))
            _fails().setdefault(key, []).append(now)
            flash("Invalid e-mail or password.", "error")         # same message for unknown e-mail and wrong password
            errors = {}
    return render_template("login.html", errors=errors, form=request.form)


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Signed out.", "ok")
    return redirect(url_for("public.home"))


# ------------------------------------------------------------------ overview
@bp.route("/admin")
@admin_required
def dashboard():
    with tx("vk_admin") as cur:
        counts = {}
        for t in ("species", "plant_family", "habitat", "region", "species_image", "audit_log"):
            cur.execute(f"SELECT count(*) AS n FROM {t}")           # fixed table names, no user input
            counts[t] = cur.fetchone()["n"]
        cur.execute("""SELECT l.log_id, l.table_name, l.action, l.changed_at, a.name FROM audit_log l
                       LEFT JOIN admin a ON a.admin_id = l.admin_id ORDER BY l.log_id DESC LIMIT 6""")
        recent = cur.fetchall()
    return render_template("admin/dashboard.html", counts=counts, recent=recent)


# ------------------------------------------------------------------ species
@bp.route("/admin/species")
@admin_required
def species_admin():
    with tx("vk_admin") as cur:
        cur.execute("SELECT * FROM species_overview ORDER BY common_name")
        rows = cur.fetchall()
    return render_template("admin/species_list.html", rows=rows)


def _species_values_form(cur):
    lk = lookups(cur)
    return lk, {f["family_id"] for f in lk["families"]}, {s["status_id"] for s in lk["statuses"]}


@bp.route("/admin/species/new", methods=["GET", "POST"])
@admin_required
def species_new():
    errors, form = {}, request.form
    with tx("vk_admin") as cur:
        lk, fam_ids, st_ids = _species_values_form(cur)
    if request.method == "POST":
        vals, errors = v.species(form, fam_ids, st_ids)
        if not errors:
            try:
                with tx("vk_admin") as cur:
                    cur.execute("CALL sp_add_species(%s::text, %s::text, %s::numeric, %s::text, %s::text, %s::boolean, "
                                "%s::text, %s::int, %s::int, %s::int, NULL::int)",
                                (vals["scientific_name"], vals["common_name"], vals["max_height_m"], vals["leaf_type"],
                                 vals["flowering_season"], vals["is_endemic"], vals["ecological_importance"],
                                 vals["family_id"], vals["status_id"], session["admin_id"]))
                    new_id = cur.fetchone()["p_id"]
                flash("Species added.", "ok")
                return redirect(url_for("admin.species_edit", sid=new_id))
            except psycopg.Error as e:
                msg = friendly(e)
                flash(msg, "error")
                errors = {"scientific_name": msg} if "scientific name" in msg.lower() else {}
        else:
            flash("Please correct the highlighted fields. Nothing was saved.", "error")
    return render_template("admin/species_form.html", lk=lk, form=form, errors=errors, leaf_types=v.LEAF_TYPES,
                           mode="new", sp=None)


def _load_manage(cur, sid):
    data = {}
    cur.execute("SELECT * FROM species WHERE species_id = %s", (sid,))
    data["sp"] = cur.fetchone()
    if not data["sp"]:
        return None
    cur.execute("SELECT local_name, language FROM species_local_name WHERE species_id = %s ORDER BY language", (sid,))
    data["names"] = cur.fetchall()
    cur.execute("""SELECT d.region_id, r.state_name, d.abundance, d.nativity FROM species_distribution d
                   JOIN region r ON r.region_id = d.region_id WHERE d.species_id = %s ORDER BY r.state_name""", (sid,))
    data["states"] = cur.fetchall()
    cur.execute("""SELECT sh.habitat_id, h.habitat_type FROM species_habitat sh JOIN habitat h ON h.habitat_id = sh.habitat_id
                   WHERE sh.species_id = %s ORDER BY h.habitat_type""", (sid,))
    data["habitats"] = cur.fetchall()
    cur.execute("SELECT image_no, image_url, plant_part FROM species_image WHERE species_id = %s ORDER BY image_no", (sid,))
    data["images"] = cur.fetchall()
    return data


@bp.route("/admin/species/<int:sid>/edit", methods=["GET", "POST"])
@admin_required
def species_edit(sid):
    errors = {}
    with tx("vk_admin") as cur:
        lk, fam_ids, st_ids = _species_values_form(cur)
        data = _load_manage(cur, sid)
    if not data:
        abort(404)
    form = request.form if request.method == "POST" else {}
    if request.method == "POST":
        vals, errors = v.species(form, fam_ids, st_ids)
        if not errors:
            try:
                with tx("vk_admin") as cur:
                    cur.execute("""UPDATE species SET scientific_name=%s, common_name=%s, max_height_m=%s, leaf_type=%s,
                                   flowering_season=%s, is_endemic=%s, ecological_importance=%s, family_id=%s, status_id=%s,
                                   admin_id=%s WHERE species_id=%s""",
                                (vals["scientific_name"], vals["common_name"], vals["max_height_m"], vals["leaf_type"],
                                 vals["flowering_season"], vals["is_endemic"], vals["ecological_importance"],
                                 vals["family_id"], vals["status_id"], session["admin_id"], sid))
                flash("Species updated.", "ok")
                return redirect(url_for("admin.species_edit", sid=sid))
            except psycopg.Error as e:
                flash(friendly(e), "error")
        else:
            flash("Please correct the highlighted fields. Nothing was saved.", "error")
    return render_template("admin/species_form.html", lk=lk, form=form, errors=errors, leaf_types=v.LEAF_TYPES,
                           mode="edit", languages=v.LANGUAGES, parts=v.PARTS, abundance=v.ABUNDANCE,
                           nativity=v.NATIVITY, **data)


@bp.route("/admin/species/<int:sid>/delete", methods=["GET", "POST"])
@admin_required
def species_delete(sid):
    with tx("vk_admin") as cur:
        data = _load_manage(cur, sid)
    if not data:
        abort(404)
    if request.method == "POST":
        try:
            with tx("vk_admin") as cur:
                cur.execute("DELETE FROM species WHERE species_id = %s", (sid,))
            flash("Species deleted (with its local names, distribution, habitat links and images).", "ok")
            return redirect(url_for("admin.species_admin"))
        except psycopg.Error as e:
            flash(friendly(e), "error")
    return render_template("admin/species_delete.html", **data)


def _attempt(sql_text, params, ok_msg, sid):
    try:
        with tx("vk_admin") as cur:
            cur.execute(sql_text, params)
        flash(ok_msg, "ok")
    except psycopg.Error as e:
        flash(friendly(e), "error")
    return redirect(url_for("admin.species_edit", sid=sid) + "#links")


def _flash_errors(errors):
    flash(" ".join(errors.values()), "error")


@bp.route("/admin/species/<int:sid>/distribution", methods=["POST"])
@admin_required
def add_distribution(sid):
    with tx("vk_admin") as cur:
        lk = lookups(cur)
    vals, errors = v.distribution(request.form, {r["region_id"] for r in lk["regions"]})
    if errors:
        _flash_errors(errors)
        return redirect(url_for("admin.species_edit", sid=sid) + "#links")
    return _attempt("INSERT INTO species_distribution (species_id, region_id, abundance, nativity) VALUES (%s,%s,%s,%s)",
                    (sid, vals["region_id"], vals["abundance"], vals["nativity"]), "Distribution added.", sid)


@bp.route("/admin/species/<int:sid>/distribution/<int:rid>/delete", methods=["POST"])
@admin_required
def del_distribution(sid, rid):
    return _attempt("DELETE FROM species_distribution WHERE species_id=%s AND region_id=%s", (sid, rid),
                    "Distribution removed.", sid)


@bp.route("/admin/species/<int:sid>/habitat", methods=["POST"])
@admin_required
def add_habitat_link(sid):
    with tx("vk_admin") as cur:
        lk = lookups(cur)
    vals, errors = v.habitat_link(request.form, {h["habitat_id"] for h in lk["habitats"]})
    if errors:
        _flash_errors(errors)
        return redirect(url_for("admin.species_edit", sid=sid) + "#links")
    return _attempt("INSERT INTO species_habitat (species_id, habitat_id) VALUES (%s,%s)", (sid, vals["habitat_id"]),
                    "Habitat linked.", sid)


@bp.route("/admin/species/<int:sid>/habitat/<int:hid>/delete", methods=["POST"])
@admin_required
def del_habitat_link(sid, hid):
    return _attempt("DELETE FROM species_habitat WHERE species_id=%s AND habitat_id=%s", (sid, hid), "Habitat unlinked.", sid)


@bp.route("/admin/species/<int:sid>/localname", methods=["POST"])
@admin_required
def add_local_name(sid):
    vals, errors = v.local_name(request.form)
    if errors:
        _flash_errors(errors)
        return redirect(url_for("admin.species_edit", sid=sid) + "#links")
    return _attempt("INSERT INTO species_local_name (species_id, local_name, language) VALUES (%s,%s,%s)",
                    (sid, vals["local_name"], vals["language"]), "Local name added.", sid)


@bp.route("/admin/species/<int:sid>/localname/delete", methods=["POST"])
@admin_required
def del_local_name(sid):
    return _attempt("DELETE FROM species_local_name WHERE species_id=%s AND local_name=%s",
                    (sid, request.form.get("local_name", "")), "Local name removed.", sid)


@bp.route("/admin/species/<int:sid>/image", methods=["POST"])
@admin_required
def add_image(sid):
    vals, errors = v.image_part(request.form)
    f = request.files.get("photo")
    if not f or not f.filename:
        errors["photo"] = "Choose an image file."
    if errors:
        _flash_errors(errors)
        return redirect(url_for("admin.species_edit", sid=sid) + "#links")
    raw = f.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        flash("The image is larger than 5 MB.", "error")
        return redirect(url_for("admin.species_edit", sid=sid) + "#links")
    import io
    try:
        probe = Image.open(io.BytesIO(raw))
        probe.verify()                                                # proves it is a real image
        img = Image.open(io.BytesIO(raw))
        fmt = img.format
        if fmt not in ("JPEG", "PNG"):
            raise UnidentifiedImageError("format")
    except Exception:
        flash("Only JPG or PNG images are accepted.", "error")
        return redirect(url_for("admin.species_edit", sid=sid) + "#links")
    ext = "jpg" if fmt == "JPEG" else "png"
    name = f"{secrets.token_hex(12)}.{ext}"
    updir = Path(current_app.config["UPLOAD_DIR"])
    updir.mkdir(parents=True, exist_ok=True)
    img.convert("RGB" if fmt == "JPEG" else "RGBA").save(updir / name, fmt)    # re-encoded under a random name
    try:
        with tx("vk_admin") as cur:
            cur.execute("SELECT coalesce(max(image_no), 0) + 1 AS n FROM species_image WHERE species_id = %s", (sid,))
            n = cur.fetchone()["n"]
            cur.execute("INSERT INTO species_image (species_id, image_no, image_url, plant_part) VALUES (%s,%s,%s,%s)",
                        (sid, n, f"/uploads/{name}", vals["plant_part"]))
        flash("Image added.", "ok")
    except psycopg.Error as e:
        (updir / name).unlink(missing_ok=True)
        flash(friendly(e), "error")
    return redirect(url_for("admin.species_edit", sid=sid) + "#links")


@bp.route("/admin/species/<int:sid>/image/<int:no>/delete", methods=["POST"])
@admin_required
def del_image(sid, no):
    return _attempt("DELETE FROM species_image WHERE species_id=%s AND image_no=%s", (sid, no), "Image removed.", sid)


# ------------------------------------------------------------------ reference data
@bp.route("/admin/reference")
@admin_required
def reference():
    with tx("vk_admin") as cur:
        cur.execute("""SELECT f.*, (SELECT count(*) FROM species s WHERE s.family_id = f.family_id) AS species
                       FROM plant_family f ORDER BY family_name""")
        families = cur.fetchall()
        cur.execute("SELECT * FROM habitat ORDER BY habitat_type")
        habitats = cur.fetchall()
        cur.execute("SELECT * FROM region ORDER BY state_name")
        regions = cur.fetchall()
    return render_template("admin/reference.html", families=families, habitats=habitats, regions=regions,
                           zones=v.ZONES, errors={}, form={})


def _reference_post(validator, sql_text, cols, ok_msg, tab):
    vals, errors = validator(request.form)
    if errors:
        flash("Please correct the highlighted fields. Nothing was saved.", "error")
        with tx("vk_admin") as cur:
            cur.execute("SELECT f.*, 0 AS species FROM plant_family f ORDER BY family_name")
            families = cur.fetchall()
            cur.execute("SELECT * FROM habitat ORDER BY habitat_type")
            habitats = cur.fetchall()
            cur.execute("SELECT * FROM region ORDER BY state_name")
            regions = cur.fetchall()
        return render_template("admin/reference.html", families=families, habitats=habitats, regions=regions,
                               zones=v.ZONES, errors=errors, form=request.form, tab=tab), 200
    try:
        with tx("vk_admin") as cur:
            cur.execute(sql_text, [vals[c] for c in cols])
        flash(ok_msg, "ok")
    except psycopg.Error as e:
        flash(friendly(e), "error")
    return redirect(url_for("admin.reference"))


@bp.route("/admin/family/new", methods=["POST"])
@admin_required
def family_new():
    return _reference_post(v.family, "INSERT INTO plant_family (family_name, order_name, description) VALUES (%s,%s,%s)",
                           ["family_name", "order_name", "description"], "Plant family added.", "family")


@bp.route("/admin/habitat/new", methods=["POST"])
@admin_required
def habitat_new():
    return _reference_post(v.habitat, "INSERT INTO habitat (habitat_type, climate, elevation_range) VALUES (%s,%s,%s)",
                           ["habitat_type", "climate", "elevation_range"], "Habitat added.", "habitat")


@bp.route("/admin/region/new", methods=["POST"])
@admin_required
def region_new():
    return _reference_post(v.region, "INSERT INTO region (state_name, geographic_zone, biogeographic_zone) VALUES (%s,%s,%s)",
                           ["state_name", "geographic_zone", "biogeographic_zone"], "State added.", "region")


# ------------------------------------------------------------------ audit log
@bp.route("/admin/audit")
@admin_required
def audit():
    table = request.args.get("table", "")
    action = request.args.get("action", "")
    where, params = [], []
    if action in ("INSERT", "UPDATE", "DELETE"):
        where.append("l.action = %s"); params.append(action)
    else:
        action = ""
    with tx("vk_admin") as cur:
        cur.execute("SELECT DISTINCT table_name FROM audit_log ORDER BY table_name")
        tables = [r["table_name"] for r in cur.fetchall()]
        if table in tables:
            where.append("l.table_name = %s"); params.append(table)
        else:
            table = ""
        sql_text = ("SELECT l.log_id, l.table_name, l.action, l.changed_at, a.name FROM audit_log l "
                    "LEFT JOIN admin a ON a.admin_id = l.admin_id")
        if where:
            sql_text += " WHERE " + " AND ".join(where)
        cur.execute(sql_text + " ORDER BY l.log_id DESC LIMIT 200", params)
        rows = cur.fetchall()
    return render_template("admin/audit.html", rows=rows, tables=tables, table=table, action=action)
