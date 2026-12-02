-- VrikshaDB | tests.sql: 20 database tests (T1-T20). Run as a superuser AFTER schema.sql, data.sql and security.sql:
--     psql -d vrikshadb -f sql/tests.sql
-- Each test prints a NOTICE line starting with "Tn PASS" or "Tn FAIL". Every test is rolled back, so the data is unchanged.

-- T1: duplicate scientific_name is rejected
DO $$ BEGIN
  BEGIN
    INSERT INTO species (scientific_name, common_name, max_height_m, leaf_type, family_id, status_id)
    VALUES ('Tectona grandis', 'Duplicate teak', 10, 'Evergreen', 1, 4);
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'T1 PASS duplicate scientific_name rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T1 FAIL %', SQLERRM;
  END;
END $$;

-- T2: species with an unknown family is rejected
DO $$ BEGIN
  BEGIN
    INSERT INTO species (scientific_name, common_name, max_height_m, leaf_type, family_id, status_id)
    VALUES ('Testus arborea', 'Test tree', 10, 'Evergreen', 999, 4);
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'T2 PASS unknown family_id rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T2 FAIL %', SQLERRM;
  END;
END $$;

-- T3: duplicate (species_id, region_id) is rejected
DO $$ BEGIN
  BEGIN
    INSERT INTO species_distribution (species_id, region_id, abundance, nativity) VALUES (1, 6, 'Rare', 'Native');
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'T3 PASS duplicate distribution row rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T3 FAIL %', SQLERRM;
  END;
END $$;

-- T4: a family that still has species cannot be deleted (ON DELETE RESTRICT)
DO $$ BEGIN
  BEGIN
    DELETE FROM plant_family WHERE family_id = 5;
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'T4 PASS family with species cannot be deleted';
            WHEN OTHERS THEN RAISE NOTICE 'T4 FAIL %', SQLERRM;
  END;
END $$;

-- T5: height 0 is rejected (height_positive)
DO $$ BEGIN
  BEGIN
    INSERT INTO species (scientific_name, common_name, max_height_m, leaf_type, family_id, status_id)
    VALUES ('Testus arborea', 'Test tree', 0, 'Evergreen', 1, 4);
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'T5 PASS height 0 rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T5 FAIL %', SQLERRM;
  END;
END $$;

-- T6: a name that is not Genus species is rejected (binomial_name)
DO $$ BEGIN
  BEGIN
    INSERT INTO species (scientific_name, common_name, max_height_m, leaf_type, family_id, status_id)
    VALUES ('tectona', 'Test tree', 10, 'Evergreen', 1, 4);
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'T6 PASS invalid scientific name rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T6 FAIL %', SQLERRM;
  END;
END $$;

-- T7: an invalid IUCN code is rejected
DO $$ BEGIN
  BEGIN
    INSERT INTO conservation_status (iucn_code, category_name) VALUES ('XX', 'Invented category');
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'T7 PASS iucn_code XX rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T7 FAIL %', SQLERRM;
  END;
END $$;

-- T8: image_no 0 is rejected
DO $$ BEGIN
  BEGIN
    INSERT INTO species_image (species_id, image_no, image_url, plant_part) VALUES (1, 0, '/x/zero.jpg', 'Leaf');
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'T8 PASS image_no 0 rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T8 FAIL %', SQLERRM;
  END;
END $$;

-- T9: INSERT, UPDATE and DELETE on species each write one audit_log row with the admin id
DO $$
DECLARE v_max bigint; v_n int;
BEGIN
  BEGIN
    SELECT coalesce(max(log_id), 0) INTO v_max FROM audit_log;
    SET LOCAL ROLE vk_admin;
    PERFORM set_config('app.admin_id', '1', true);
    INSERT INTO species (scientific_name, common_name, max_height_m, leaf_type, family_id, status_id, admin_id)
    VALUES ('Testus arborea', 'Test tree', 5, 'Evergreen', 1, 7, 1);
    UPDATE species SET max_height_m = 6 WHERE scientific_name = 'Testus arborea';
    DELETE FROM species WHERE scientific_name = 'Testus arborea';
    SELECT count(*) INTO v_n FROM audit_log WHERE log_id > v_max AND admin_id = 1 AND table_name = 'species';
    IF v_n = 3 THEN RAISE NOTICE 'T9 PASS 3 audit rows with admin id 1';
    ELSE RAISE NOTICE 'T9 FAIL % audit rows', v_n; END IF;
    RAISE EXCEPTION 'rollback';
  EXCEPTION WHEN OTHERS THEN IF SQLERRM <> 'rollback' THEN RAISE NOTICE 'T9 FAIL %', SQLERRM; END IF;
  END;
END $$;

-- T10: sp_add_species with an unknown status raises an error
DO $$
DECLARE v_id int;
BEGIN
  BEGIN
    CALL sp_add_species('Testus nova'::text, 'Test'::text, 5::numeric, 'Evergreen'::text, NULL::text, false,
                        NULL::text, 1::int, 999::int, 1::int, v_id);
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'T10 PASS unknown status refused by the procedure';
            WHEN OTHERS THEN RAISE NOTICE 'T10 FAIL %', SQLERRM;
  END;
END $$;

-- T11: view threatened_species_by_state has exactly one row per threatened species-state pair, all CR / EN / VU
DO $$
DECLARE v_n int; v_expected int; v_ok boolean;
BEGIN
  SELECT count(*), bool_and(iucn_code IN ('CR', 'EN', 'VU')) INTO v_n, v_ok FROM threatened_species_by_state;
  SELECT count(*) INTO v_expected FROM species_distribution d
    JOIN species s ON s.species_id = d.species_id JOIN conservation_status cs ON cs.status_id = s.status_id
   WHERE cs.iucn_code IN ('CR', 'EN', 'VU');
  IF v_n = v_expected AND v_n > 0 AND v_ok THEN RAISE NOTICE 'T11 PASS view has % rows, all CR/EN/VU', v_n;
  ELSE RAISE NOTICE 'T11 FAIL % rows, expected %, only-threatened=%', v_n, v_expected, v_ok; END IF;
END $$;

-- T12: a visitor cannot INSERT into species
DO $$ BEGIN
  BEGIN
    SET LOCAL ROLE vk_public;
    INSERT INTO species (scientific_name, common_name, max_height_m, leaf_type, family_id, status_id)
    VALUES ('Testus arborea', 'Test tree', 5, 'Evergreen', 1, 7);
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'T12 PASS visitor INSERT on species denied';
            WHEN OTHERS THEN RAISE NOTICE 'T12 FAIL %', SQLERRM;
  END;
END $$;

-- T13: a visitor cannot read admin
DO $$ BEGIN
  BEGIN
    SET LOCAL ROLE vk_public;
    PERFORM count(*) FROM admin;
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'T13 PASS visitor SELECT on admin denied';
            WHEN OTHERS THEN RAISE NOTICE 'T13 FAIL %', SQLERRM;
  END;
END $$;

-- T14: a visitor cannot read audit_log
DO $$ BEGIN
  BEGIN
    SET LOCAL ROLE vk_public;
    PERFORM count(*) FROM audit_log;
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'T14 PASS visitor SELECT on audit_log denied';
            WHEN OTHERS THEN RAISE NOTICE 'T14 FAIL %', SQLERRM;
  END;
END $$;

-- T15: even an administrator cannot read password_hash
DO $$ BEGIN
  BEGIN
    SET LOCAL ROLE vk_admin;
    PERFORM password_hash FROM admin;
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'T15 PASS administrator SELECT on password_hash denied';
            WHEN OTHERS THEN RAISE NOTICE 'T15 FAIL %', SQLERRM;
  END;
END $$;

-- T16: vk_admin_login returns the id for the right password and NULL for a wrong one
DO $$
DECLARE v_ok int; v_bad int;
BEGIN
  BEGIN
    UPDATE admin SET password_hash = crypt('Test-Pass-1', gen_salt('bf', 12)) WHERE admin_id = 1;
    v_ok  := vk_admin_login('Admin.One@vrikshadb.org', 'Test-Pass-1');
    v_bad := vk_admin_login('admin.one@vrikshadb.org', 'wrong-password');
    IF v_ok = 1 AND v_bad IS NULL THEN RAISE NOTICE 'T16 PASS right password gives id 1, wrong password gives NULL';
    ELSE RAISE NOTICE 'T16 FAIL ok=% bad=%', v_ok, v_bad; END IF;
    RAISE EXCEPTION 'rollback';
  EXCEPTION WHEN OTHERS THEN IF SQLERRM <> 'rollback' THEN RAISE NOTICE 'T16 FAIL %', SQLERRM; END IF;
  END;
END $$;

-- T17: an SQL-injection payload as e-mail is treated as plain text
DO $$
DECLARE v int;
BEGIN
  v := vk_admin_login($q$' OR '1'='1$q$, 'x');
  IF v IS NULL THEN RAISE NOTICE 'T17 PASS injection payload returns nothing';
  ELSE RAISE NOTICE 'T17 FAIL returned %', v; END IF;
END $$;

-- T18: deleting species 8 removes all its child rows (local names + states + habitats + images)
DO $$
DECLARE v_before int; v_after int;
BEGIN
  BEGIN
    SELECT (SELECT count(*) FROM species_local_name WHERE species_id = 8) + (SELECT count(*) FROM species_distribution WHERE species_id = 8)
         + (SELECT count(*) FROM species_habitat WHERE species_id = 8) + (SELECT count(*) FROM species_image WHERE species_id = 8)
      INTO v_before;
    DELETE FROM species WHERE species_id = 8;
    SELECT (SELECT count(*) FROM species_local_name WHERE species_id = 8) + (SELECT count(*) FROM species_distribution WHERE species_id = 8)
         + (SELECT count(*) FROM species_habitat WHERE species_id = 8) + (SELECT count(*) FROM species_image WHERE species_id = 8)
      INTO v_after;
    IF v_before >= 8 AND v_after = 0 THEN RAISE NOTICE 'T18 PASS % child rows removed with the species', v_before;
    ELSE RAISE NOTICE 'T18 FAIL before=% after=%', v_before, v_after; END IF;
    RAISE EXCEPTION 'rollback';
  EXCEPTION WHEN OTHERS THEN IF SQLERRM <> 'rollback' THEN RAISE NOTICE 'T18 FAIL %', SQLERRM; END IF;
  END;
END $$;

-- T19: a traditional-use row needs a non-blank formulation and source
DO $$ BEGIN
  BEGIN
    INSERT INTO species_traditional_use (species_id, formulation, source_text, part_used) VALUES (1, '   ', 'Test source', 'Bark');
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'T19 PASS blank formulation rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T19 FAIL %', SQLERRM;
  END;
END $$;

-- T20: deleting a species removes its traditional-use rows (ON DELETE CASCADE); Bael (Aegle marmelos) has a Dashamoola row
DO $$
DECLARE v_id int; v_before int; v_after int;
BEGIN
  BEGIN
    SELECT species_id INTO v_id FROM species WHERE scientific_name = 'Aegle marmelos';
    SELECT count(*) INTO v_before FROM species_traditional_use WHERE species_id = v_id;
    DELETE FROM species WHERE species_id = v_id;
    SELECT count(*) INTO v_after FROM species_traditional_use WHERE species_id = v_id;
    IF v_before >= 1 AND v_after = 0 THEN RAISE NOTICE 'T20 PASS % traditional-use row(s) removed with the species', v_before;
    ELSE RAISE NOTICE 'T20 FAIL before=% after=%', v_before, v_after; END IF;
    RAISE EXCEPTION 'rollback';
  EXCEPTION WHEN OTHERS THEN IF SQLERRM <> 'rollback' THEN RAISE NOTICE 'T20 FAIL %', SQLERRM; END IF;
  END;
END $$;

-- T21: a forest type whose minimum rainfall is above its maximum is rejected (habitat_rain_order)
DO $$ BEGIN
  BEGIN
    INSERT INTO habitat (habitat_type, climate, elevation_range, rain_min_mm, rain_max_mm) VALUES ('Test forest', 'x', '0-10 m', 3000, 1000);
    RAISE EXCEPTION 'accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'T21 PASS rainfall range with min above max rejected';
            WHEN OTHERS THEN RAISE NOTICE 'T21 FAIL %', SQLERRM;
  END;
END $$;
