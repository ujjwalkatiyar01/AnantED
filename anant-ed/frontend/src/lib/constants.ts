/**
 * The seeded demo class.
 *
 * A teacher can own several classes; the API takes a class code on every
 * class-scoped route and enforces ownership server-side. Until a class picker
 * exists, both the class sheet and the upload form use this one — matching
 * scripts/seed_db.py so a fresh clone works with no configuration.
 */
export const DEFAULT_CLASS_CODE = 'CS201';
