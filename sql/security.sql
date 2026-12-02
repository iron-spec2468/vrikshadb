-- VrikshaDB | security.sql: roles, privileges, login function, audit trigger, safe insert procedure
-- Run after schema.sql and data.sql (as a superuser, e.g. postgres). Safe to re-run.

-- ---------------------------------------------------------------- roles
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vk_owner')  THEN CREATE ROLE vk_owner  NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vk_public') THEN CREATE ROLE vk_public NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vk_admin')  THEN CREATE ROLE vk_admin  NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vk_web')    THEN CREATE ROLE vk_web LOGIN NOINHERIT; END IF;
END $$;
-- the password of vk_web is set by scripts/setup_db.py from the .env file
GRANT vk_public TO vk_admin;
GRANT vk_public, vk_admin TO vk_web;      -- vk_web is NOINHERIT: it can only act through SET LOCAL ROLE

-- every table and view belongs to the non-login role vk_owner
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT tablename AS n FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I OWNER TO vk_owner', r.n);
  END LOOP;
  FOR r IN SELECT viewname AS n FROM pg_views WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER VIEW public.%I OWNER TO vk_owner', r.n);
  END LOOP;
END $$;

-- ---------------------------------------------------------------- login function (the hash never leaves the database)
CREATE OR REPLACE FUNCTION vk_admin_login(p_email text, p_password text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE v_id integer;
BEGIN
  SELECT admin_id INTO v_id FROM admin
  WHERE email = lower(p_email) AND password_hash = crypt(p_password, password_hash);   -- pgcrypto
  RETURN v_id;                                   -- NULL when e-mail unknown or password wrong
EXCEPTION WHEN OTHERS THEN
  RETURN NULL;                                   -- e.g. a placeholder hash that is not valid bcrypt
END $$;
ALTER FUNCTION vk_admin_login(text, text) OWNER TO vk_owner;
REVOKE ALL ON FUNCTION vk_admin_login(text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION vk_admin_login(text, text) TO vk_public;

-- ---------------------------------------------------------------- audit trail
CREATE OR REPLACE FUNCTION audit_row() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
  INSERT INTO audit_log (admin_id, table_name, action)
  VALUES (NULLIF(current_setting('app.admin_id', true), '')::int, TG_TABLE_NAME, TG_OP);
  RETURN NULL;
END $$;
ALTER FUNCTION audit_row() OWNER TO vk_owner;
REVOKE ALL ON FUNCTION audit_row() FROM PUBLIC;

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['species','species_local_name','species_distribution','species_habitat',
                           'species_image','plant_family','habitat','region'] LOOP
    EXECUTE format('DROP TRIGGER IF EXISTS trg_%s_audit ON public.%I', t, t);
    EXECUTE format('CREATE TRIGGER trg_%s_audit AFTER INSERT OR UPDATE OR DELETE ON public.%I
                    FOR EACH ROW EXECUTE FUNCTION audit_row()', t, t);
  END LOOP;
END $$;

-- ---------------------------------------------------------------- safe species insert
CREATE OR REPLACE PROCEDURE sp_add_species(p_sci text, p_common text, p_height numeric, p_leaf text,
    p_season text, p_endemic boolean, p_importance text, p_family int, p_status int, p_admin int,
    INOUT p_id int DEFAULT NULL)
LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM plant_family WHERE family_id = p_family) THEN
    RAISE EXCEPTION 'Unknown family %', p_family USING ERRCODE = '23503'; END IF;
  IF NOT EXISTS (SELECT 1 FROM conservation_status WHERE status_id = p_status) THEN
    RAISE EXCEPTION 'Unknown status %', p_status USING ERRCODE = '23503'; END IF;
  IF p_admin IS NOT NULL AND NOT EXISTS (SELECT 1 FROM admin WHERE admin_id = p_admin) THEN
    RAISE EXCEPTION 'Unknown administrator %', p_admin USING ERRCODE = '23503'; END IF;
  INSERT INTO species (scientific_name, common_name, max_height_m, leaf_type, flowering_season,
                       is_endemic, ecological_importance, family_id, status_id, admin_id)
  VALUES (p_sci, p_common, p_height, p_leaf, p_season, p_endemic, p_importance, p_family, p_status, p_admin)
  RETURNING species_id INTO p_id;
END $$;
ALTER PROCEDURE sp_add_species(text,text,numeric,text,text,boolean,text,int,int,int,int) OWNER TO vk_owner;
REVOKE ALL ON PROCEDURE sp_add_species(text,text,numeric,text,text,boolean,text,int,int,int,int) FROM PUBLIC;
GRANT EXECUTE ON PROCEDURE sp_add_species(text,text,numeric,text,text,boolean,text,int,int,int,int) TO vk_admin;

-- ---------------------------------------------------------------- privileges
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, vk_public, vk_admin, vk_web;

GRANT SELECT ON plant_family, conservation_status, species, species_local_name, habitat, region,
  species_distribution, species_habitat, species_image, species_traditional_use, species_provenance, species_overview,
  species_photo, threatened_species_by_state TO vk_public;

GRANT INSERT, UPDATE, DELETE ON species, species_local_name, species_distribution, species_habitat,
  species_image, plant_family, habitat, region TO vk_admin;
GRANT SELECT (admin_id, name, email) ON admin TO vk_admin;        -- never password_hash
GRANT SELECT ON audit_log TO vk_admin;
