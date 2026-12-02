-- TEST-ONLY stand-in for pgcrypto's crypt() and gen_salt().
-- Used by the automated tests when the embedded PostgreSQL has no pgcrypto extension.
-- It is NOT bcrypt and must never be used outside the test harness; real installs use the pgcrypto extension.
CREATE OR REPLACE FUNCTION gen_salt(kind text, cost int DEFAULT 12) RETURNS text
LANGUAGE sql VOLATILE AS $$
  SELECT '$2x$' || lpad(cost::text, 2, '0') || '$' || substr(md5(random()::text || clock_timestamp()::text), 1, 22)
$$;
CREATE OR REPLACE FUNCTION crypt(pw text, salt text) RETURNS text
LANGUAGE sql IMMUTABLE AS $$
  SELECT substr(salt, 1, 29) || substr(encode(sha256(convert_to(substr(salt, 1, 29) || pw, 'UTF8')), 'hex'), 1, 31)
$$;
